from datetime import date, datetime, time

from sqlalchemy.orm import Session

from app.core.exceptions import not_found
from app.core.masking import mask_text
from app.core.pagination import Page, PageParams
from app.domains.chat import repository as repo
from app.domains.chat.models import ChatMessage
from app.domains.chat.schemas import ChatLogDetail, ChatLogItem, ChatLogMessage
from app.domains.chat.service import ROLE_ASSISTANT, ROLE_USER
from app.domains.order.service import KST

PREVIEW_LENGTH = 50


def _last_preview(messages: list[ChatMessage], role: str) -> str | None:
    for m in reversed(messages):
        if m.role == role:
            return mask_text(m.content)[:PREVIEW_LENGTH]
    return None


def admin_list(
    db: Session,
    failed_only: bool,
    user_id: int | None,
    date_from: date | None,
    date_to: date | None,
    page: PageParams,
) -> Page[ChatLogItem]:
    since = datetime.combine(date_from, time.min, tzinfo=KST) if date_from else None
    until = datetime.combine(date_to, time.max, tzinfo=KST) if date_to else None
    sessions, total = repo.search_sessions(db, failed_only, user_id, since, until, page)
    items = [
        ChatLogItem(
            session_id=s.session_key,
            user_id=s.user_id,
            last_message_at=s.last_message_at,
            message_count=len(s.messages),
            failed_count=sum(m.is_failed for m in s.messages),
            question=_last_preview(s.messages, ROLE_USER),
            answer=_last_preview(s.messages, ROLE_ASSISTANT),
        )
        for s in sessions
    ]
    return Page(items=items, total=total, page=page.page, page_size=page.page_size)


def admin_get(db: Session, session_key: str) -> ChatLogDetail:
    session = repo.get_session_by_key(db, session_key)
    if session is None:
        raise not_found("대화")

    messages = [
        ChatLogMessage(
            id=m.id,
            role=m.role,
            content=mask_text(m.content),
            is_failed=m.is_failed,
            model_name=m.model_name,
            latency_ms=m.latency_ms,
            created_at=m.created_at,
        )
        for m in repo.list_messages(db, session.id)
    ]
    return ChatLogDetail(
        session_id=session.session_key,
        user_id=session.user_id,
        started_at=session.started_at,
        messages=messages,
    )
