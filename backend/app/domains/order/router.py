from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.deps import CurrentUser, DbSession
from app.core.pagination import Page, PageParams, page_params
from app.domains.order import service
from app.domains.order.schemas import OrderCreate, OrderListItem, OrderOut, OrderStatus


router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("", response_model=OrderOut, status_code=201)
def place_order(body: OrderCreate, user: CurrentUser, db: DbSession):
    return service.place_order(db, user, body)


@router.get("", response_model=Page[OrderListItem])
def list_mine(
    user: CurrentUser,
    page: Annotated[PageParams, Depends(page_params)],
    db: DbSession,
    status: OrderStatus | None = None,
):
    return service.list_mine(db, user, status, page)


@router.get("/{order_id}", response_model=OrderOut)
def get_mine(order_id: int, user: CurrentUser, db: DbSession):
    return service.get_mine(db, user, order_id)


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_mine(order_id: int, user: CurrentUser, db: DbSession):
    return service.cancel_mine(db, user, order_id)
