from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.deps import AdminUser, DbSession, get_admin_user
from app.core.pagination import Page, PageParams, page_params
from app.domains.order import service
from app.domains.order.schemas import AdminOrderOut, OrderListItem, OrderStatus, StatusChange

router = APIRouter(
    prefix="/api/admin/orders",
    tags=["admin"],
    dependencies=[Depends(get_admin_user)],
)


@router.get("", response_model=Page[OrderListItem])
def list_orders(
    db: DbSession,
    page: Annotated[PageParams, Depends(page_params)],
    status: OrderStatus | None = None,
    keyword: Annotated[str | None, Query(max_length=50)] = None,
):
    return service.admin_list(db, status, keyword, page)


@router.get("/{order_id}", response_model=AdminOrderOut)
def get_order(order_id: int, db: DbSession):
    return service.admin_get(db, order_id)


@router.patch("/{order_id}/status", response_model=AdminOrderOut)
def change_status(order_id: int, body: StatusChange, admin: AdminUser, db: DbSession):
    return service.admin_change_status(db, admin, order_id, body.status)
