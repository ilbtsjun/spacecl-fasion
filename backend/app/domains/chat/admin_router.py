from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.deps import DbSession, get_admin_user
from app.core.pagination import Page, PageParams, page_params
from app.domains.chat import admin_service
from app.domains.chat.schemas import ChatLogDetail, ChatLogItem

router = APIRouter(
    prefix="/api/admin/chat-logs",
    tags=["admin"],
    dependencies=[Depends(get_admin_user)],
)


@router.get("", response_model=Page[ChatLogItem])
def list_chat_logs(
    db: DbSession,
    page: Annotated[PageParams, Depends(page_params)],
    failed_only: Annotated[bool, Query(alias="failedOnly")] = False,
    user_id: Annotated[int | None, Query(alias="userId")] = None,
    date_from: Annotated[date | None, Query(alias="dateFrom")] = None,
    date_to: Annotated[date | None, Query(alias="dateTo")] = None,
):
    return admin_service.admin_list(db, failed_only, user_id, date_from, date_to, page)


@router.get("/{session_id}", response_model=ChatLogDetail)
def get_chat_log(session_id: str, db: DbSession):
    return admin_service.admin_get(db, session_id)
