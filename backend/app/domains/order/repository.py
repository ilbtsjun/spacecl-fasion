from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.pagination import PageParams, paginate
from app.domains.order.models import Order, OrderItem

_WITH_ITEMS = selectinload(Order.items).selectinload(OrderItem.product)


def get_order(db: Session, order_id: int, user_id: int, for_update: bool = False) -> Order | None:
    stmt = (
        select(Order)
        .where(Order.id == order_id, Order.user_id == user_id)
        .options(_WITH_ITEMS)
    )
    if for_update:
        stmt = stmt.with_for_update(of=Order).execution_options(populate_existing=True)
    return db.scalar(stmt)


def list_by_user(
    db: Session, user_id: int, status: str | None, page: PageParams
) -> tuple[list[Order], int]:
    stmt = select(Order).where(Order.user_id == user_id)
    if status:
        stmt = stmt.where(Order.status == status)
    stmt = stmt.order_by(Order.ordered_at.desc(), Order.id.desc()).options(_WITH_ITEMS)
    return paginate(db, stmt, page)
