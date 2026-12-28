"""챗봇 로직(세션, 답변 스트리밍). commit은 service에서 한다. 담당: AI.

답변 흐름:
  1) 의도·조건 추출(규칙 기반)  2) DB에서 근거 조회  3) 근거가 없으면 고정 응답, 있으면 LLM 스트리밍
  4) LLM 실패 시 대체 응답  5) 답변·상품 카드 저장
  답하지 못한 경우에는 done의 faqs에 대신 물어볼 FAQ 질문을 담는다.
SSE 이벤트: meta(의도) -> products(선택) -> token(여러 번) -> done. 중간에 끊기면 done의 interrupted로 알린다.
"""

import json
import logging
import time
from collections.abc import AsyncIterator, Callable
from contextlib import aclosing
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.ai import fallback, prompts, retrieval
from app.ai.intent import (
    Conditions,
    Intent,
    classify,
    extract_conditions,
    is_follow_up,
    merge_conditions,
    previous_search,
    wants_cheaper,
    wants_others,
)
from app.ai.llm_client import LLMUnavailable, stream_chat
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.exceptions import not_found
from app.core.pagination import PageParams
from app.domains.chat import repository
from app.domains.chat.models import ChatMessage, ChatSession
from app.domains.user.models import User

logger = logging.getLogger(__name__)

HISTORY_LIMIT = 10  # LLM에 보내는 이전 메시지 수
SEARCH_LIMIT = 40  # 이어 묻는 질문의 조건을 찾아볼 이전 메시지 수
CODE_MARKERS = ("```", "<svg", "<html", "<script")  # 답변에 나오면 상담을 벗어난 것으로 보고 멈춘다.
SESSION_TTL = timedelta(days=7)  # 마지막 메시지 이후 이 기간이 지나면 세션이 만료된다.

ROLE_USER = "USER"
ROLE_ASSISTANT = "ASSISTANT"


@dataclass
class Turn:
    """사용자 메시지 한 번을 처리하는 데 필요한 값 묶음."""

    session_id: int
    content: str
    intent: Intent
    conditions: Conditions
    history: list[dict] = field(default_factory=list)
    products: list[dict] = field(default_factory=list)
    faqs: list[dict] = field(default_factory=list)
    suggested_faqs: list[str] = field(default_factory=list)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _is_expired(session: ChatSession) -> bool:
    expires_at = session.expires_at
    if expires_at is None:
        return False
    if expires_at.tzinfo is None:  # SQLite는 시간대 없이 돌려준다(UTC로 저장됨).
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at <= _now()


def _get_active_session(db: Session, session_key: str, user: User | None) -> ChatSession:
    session = repository.get_session_by_key(db, session_key)
    if session is None or _is_expired(session):
        raise not_found("대화 세션")
    # 회원이 만든 세션은 그 회원만 볼 수 있다(존재 여부를 숨기려고 404로 답한다).
    if session.user_id is not None and (user is None or user.id != session.user_id):
        raise not_found("대화 세션")
    return session


def create_session(db: Session, user: User | None = None) -> dict:
    user_id = user.id if user is not None else None
    session = repository.create_session(db, user_id, expires_at=_now() + SESSION_TTL)
    db.commit()
    return {"id": session.session_key, "created_at": session.started_at}


def list_sessions(db: Session, user: User) -> list[dict]:
    sessions, _ = repository.search_sessions(
        db, False, user.id, _now() - SESSION_TTL, None, PageParams(1, 20)
    )
    return [
        {
            "id": s.session_key,
            "title": s.messages[0].content[:50],
            "last_message_at": s.last_message_at,
        }
        for s in sessions
    ]


def list_messages(db: Session, session_key: str, user: User | None = None) -> list[dict]:
    session = _get_active_session(db, session_key, user)
    messages = repository.list_messages(db, session.id)
    links = repository.product_ids_by_message(db, [m.id for m in messages])
    wanted = sorted({pid for ids in links.values() for pid in ids})
    cards = retrieval.get_product_cards(db, wanted)
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "is_failed": m.is_failed,
            "created_at": m.created_at,
            "products": [cards[pid] for pid in links.get(m.id, []) if pid in cards],
        }
        for m in messages
    ]


def _continue_search(
    db: Session,
    content: str,
    conditions: Conditions,
    recent: list[ChatMessage],
    default_gender: str | None,
) -> tuple[Intent, Conditions, list[dict]] | None:
    """앞 질문에 이어지는 질문의 (의도, 합친 조건, 상품). 이어받을 검색이 없으면 None."""
    previous = previous_search([m.content for m in recent if m.role == ROLE_USER])
    if previous is None:
        return None
    intent, merged = previous[0], merge_conditions(previous[1], conditions)
    merged.gender = merged.gender or default_gender

    shown = repository.product_ids_by_message(db, [m.id for m in recent])
    last_ids = shown[max(shown)] if shown else []
    cards = retrieval.get_product_cards(db, last_ids)
    cheaper, others = wants_cheaper(content), wants_others(content)
    if cards and conditions.is_empty() and not cheaper and not others:
        return intent, merged, [cards[pid] for pid in last_ids if pid in cards]

    if cards and cheaper:
        prices = [card["finalPrice"] for card in cards.values()]
        is_outfit = intent is Intent.RECOMMEND and merged.category is None
        merged.min_price = None
        merged.max_price = (sum(prices) if is_outfit else min(prices)) - 1
    exclude_ids = [pid for ids in shown.values() for pid in ids] if others else []
    products = retrieval.search_products(
        db, merged, outfit=intent is Intent.RECOMMEND, exclude_ids=exclude_ids
    )
    return intent, merged, products


def prepare_turn(
    db: Session, session_key: str, content: str, user: User | None = None
) -> Turn:
    """세션 확인, 의도 분류, 근거 조회, 사용자 메시지 저장까지 한다(스트리밍 전에 끝나야 하는 DB 작업)."""
    session = _get_active_session(db, session_key, user)
    if session.user_id is None and user is not None:
        session.user_id = user.id

    # 이번 질문을 저장하기 전에 이전 대화를 읽는다.
    recent = repository.recent_messages(db, session.id, SEARCH_LIMIT)
    history = [{"role": m.role.lower(), "content": m.content} for m in recent[-HISTORY_LIMIT:]]

    conditions = extract_conditions(content)
    intent = classify(content, conditions)
    # 질문에 성별이 없으면 회원 프로필의 성별을 쓴다.
    profile = user.profile if user is not None else None
    profile_gender = profile.gender if profile is not None and profile.gender in ("M", "F") else None

    faqs = retrieval.search_faqs(db, content)
    products: list[dict] = []
    if any(f["question"] == content for f in faqs):
        intent = Intent.POLICY
    elif is_follow_up(content, conditions, intent) and (
        found := _continue_search(db, content, conditions, recent, profile_gender)
    ):
        intent, conditions, products = found
    elif intent in (Intent.RECOMMEND, Intent.PRODUCT):
        if conditions.gender is None and profile_gender:
            conditions.gender = profile_gender
        products = retrieval.search_products(db, conditions, outfit=intent is Intent.RECOMMEND)
    elif intent is Intent.OTHER and faqs:
        intent = Intent.POLICY
    if intent is not Intent.POLICY:
        faqs = []
    suggested_faqs = [q for q in retrieval.suggest_faqs(db, 4) if q != content][:3]

    repository.add_message(db, session.id, ROLE_USER, content)
    now = _now()
    session.last_message_at = now
    session.expires_at = now + SESSION_TTL
    db.commit()

    return Turn(
        session.id, content, intent, conditions, history, products, faqs, suggested_faqs
    )


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _save_assistant(
    session_factory: Callable[[], Session],
    turn: Turn,
    text: str,
    *,
    is_failed: bool,
    model_name: str | None,
    latency_ms: int | None,
) -> int:
    """스트리밍이 끝난 뒤 답변과 상품 카드를 저장한다. 요청용 세션은 이미 닫혔을 수 있어 새 세션을 쓴다."""
    db = session_factory()
    try:
        message = repository.add_message(
            db,
            turn.session_id,
            ROLE_ASSISTANT,
            text,
            is_failed=is_failed,
            model_name=model_name,
            latency_ms=latency_ms,
        )
        if turn.products:
            repository.add_message_products(db, message.id, [p["id"] for p in turn.products])
        db.commit()
        return message.id
    finally:
        db.close()


async def stream_turn(
    turn: Turn, session_factory: Callable[[], Session] | None = None
) -> AsyncIterator[str]:
    session_factory = session_factory or SessionLocal
    settings = get_settings()
    parts: list[str] = []
    interrupted = False
    is_failed = False
    unanswered = False
    model_name: str | None = None
    latency_ms: int | None = None
    saved = False

    def save_args() -> dict:
        return {"is_failed": is_failed, "model_name": model_name, "latency_ms": latency_ms}

    yield _sse("meta", {"intent": turn.intent.value})
    if turn.products:
        yield _sse("products", {"items": turn.products})

    try:
        fixed = fallback.fixed_reply(
            turn.intent, has_products=bool(turn.products), has_faqs=bool(turn.faqs)
        )
        if fixed is not None:
            unanswered = turn.intent is not Intent.GREETING
            parts.append(fixed)
            yield _sse("token", {"text": fixed})
        else:
            messages = prompts.build_messages(
                turn.history, turn.content, products=turn.products, faqs=turn.faqs
            )
            started = time.perf_counter()
            try:
                async with aclosing(stream_chat(messages)) as tokens:
                    async for token in tokens:
                        if any(marker in "".join(parts) + token for marker in CODE_MARKERS):
                            token = f"\n\n{fallback.OFF_TOPIC}"
                            unanswered = True
                        parts.append(token)
                        yield _sse("token", {"text": token})
                        if unanswered:
                            break
                model_name = settings.ANTHROPIC_MODEL
                latency_ms = int((time.perf_counter() - started) * 1000)
            except LLMUnavailable as exc:
                logger.warning("LLM을 사용할 수 없어 대체 응답을 보냅니다: %s", exc)
                is_failed = True
                if parts:
                    interrupted = True  # 이미 보낸 앞부분은 그대로 두고 끝낸다.
                    model_name = settings.ANTHROPIC_MODEL
                else:
                    text = fallback.llm_unavailable_reply(
                        has_products=bool(turn.products), faqs=turn.faqs
                    )
                    parts.append(text)
                    yield _sse("token", {"text": text})

        message_id = await run_in_threadpool(
            lambda: _save_assistant(session_factory, turn, "".join(parts), **save_args())
        )
        saved = True
        yield _sse(
            "done",
            {
                "messageId": message_id,
                "intent": turn.intent.value,
                "interrupted": interrupted,
                "faqs": turn.suggested_faqs if unanswered or is_failed else [],
            },
        )
    finally:
        # 사용자가 연결을 끊어 중간에 멈춘 경우에도 지금까지의 답변은 남긴다.
        if not saved and parts:
            try:
                _save_assistant(
                    session_factory, turn, "".join(parts), **{**save_args(), "is_failed": True}
                )
            except Exception:
                logger.exception("중단된 답변 저장에 실패했습니다.")
