from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.deps import DbSession, get_admin_user
from app.core.pagination import Page, PageParams, page_params
from app.domains.user import service
from app.domains.user.schemas import AdminUserDetail, AdminUserListItem

router = APIRouter(
    prefix="/api/admin/users",
    tags=["admin"],
    dependencies=[Depends(get_admin_user)],
)


@router.get("", response_model=Page[AdminUserListItem])
def list_users(
    db: DbSession,
    page: Annotated[PageParams, Depends(page_params)],
    keyword: Annotated[str | None, Query(max_length=50)] = None,
):
    return service.admin_list(db, keyword, page)


@router.get("/{user_id}", response_model=AdminUserDetail)
def get_user(user_id: int, db: DbSession):
    return service.admin_get(db, user_id)


@router.post("/{user_id}/suspend", response_model=AdminUserDetail)
def suspend_user(user_id: int, db: DbSession):
    return service.admin_set_suspended(db, user_id, True)


@router.post("/{user_id}/restore", response_model=AdminUserDetail)
def restore_user(user_id: int, db: DbSession):
    return service.admin_set_suspended(db, user_id, False)
