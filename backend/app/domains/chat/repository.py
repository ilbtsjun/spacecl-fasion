"""챗봇 DB 조회. 담당: AI."""

from datetime import datetime

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.pagination import PageParams, paginate
from app.domains.chat.models import ChatMessage, ChatMessageProduct, ChatSession


def create_session(db: Session, user_id: int | None, expires_at: datetime) -> ChatSession:
    session = ChatSession(user_id=user_id, expires_at=expires_at)
    db.add(session)
    db.flush()  # id와 started_at을 얻기 위해. commit은 service에서 한다.
    db.refresh(session)
    return session


def get_session_by_key(db: Session, session_key: str) -> ChatSession | None:
    return db.scalar(select(ChatSession).where(ChatSession.session_key == session_key))


def add_message(
    db: Session,
    session_id: int,
    role: str,
    content: str,
    *,
    is_failed: bool = False,
    model_name: str | None = None,
    latency_ms: int | None = None,
) -> ChatMessage:
    message = ChatMessage(
        session_id=session_id,
        role=role,
        content=content,
        is_failed=is_failed,
        model_name=model_name,
        latency_ms=latency_ms,
    )
    db.add(message)
    db.flush()
    db.refresh(message)
    return message


def add_message_products(db: Session, message_id: int, product_ids: list[int]) -> None:
    for order, product_id in enumerate(product_ids):
        db.add(ChatMessageProduct(message_id=message_id, product_id=product_id, display_order=order))
    db.flush()


def list_messages(db: Session, session_id: int) -> list[ChatMessage]:
    stmt = select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.id)
    return list(db.scalars(stmt))


def recent_messages(db: Session, session_id: int, limit: int = 10) -> list[ChatMessage]:
    """최근 limit개를 오래된 순으로."""
    stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.id.desc())
        .limit(limit)
    )
    return list(reversed(list(db.scalars(stmt))))


def product_ids_by_message(db: Session, message_ids: list[int]) -> dict[int, list[int]]:
    """메시지별 상품 ID 목록(표시 순서대로)."""
    if not message_ids:
        return {}
    stmt = (
        select(ChatMessageProduct)
        .where(ChatMessageProduct.message_id.in_(message_ids))
        .order_by(ChatMessageProduct.message_id, ChatMessageProduct.display_order)
    )
    result: dict[int, list[int]] = {}
    for link in db.scalars(stmt):
        result.setdefault(link.message_id, []).append(link.product_id)
    return result


def search_sessions(
    db: Session,
    failed_only: bool,
    user_id: int | None,
    since: datetime | None,
    until: datetime | None,
    page: PageParams,
) -> tuple[list[ChatSession], int]:
    stmt = (
        select(ChatSession)
        .options(selectinload(ChatSession.messages))
        .where(ChatSession.last_message_at.is_not(None))
    )
    if failed_only:
        stmt = stmt.where(ChatSession.messages.any(ChatMessage.is_failed))
    if user_id is not None:
        stmt = stmt.where(ChatSession.user_id == user_id)
    if since is not None:
        stmt = stmt.where(ChatSession.last_message_at >= since)
    if until is not None:
        stmt = stmt.where(ChatSession.last_message_at <= until)
    stmt = stmt.order_by(ChatSession.last_message_at.desc(), ChatSession.id.desc())
    return paginate(db, stmt, page)


def fail_rate(db: Session, since: datetime) -> float | None:
    stmt = select(func.avg(case((ChatMessage.is_failed, 1), else_=0))).where(
        ChatMessage.role == "ASSISTANT",
        ChatMessage.created_at >= since,
    )
    rate = db.scalar(stmt)
    return None if rate is None else round(float(rate), 3)
