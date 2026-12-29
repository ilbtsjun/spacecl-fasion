from datetime import date, datetime

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.pagination import PageParams, paginate
from app.domains.order.models import Order, OrderItem

_WITH_ITEMS = selectinload(Order.items).selectinload(OrderItem.product)


def get_order(
    db: Session, order_id: int, user_id: int | None = None, for_update: bool = False
) -> Order | None:
    stmt = select(Order).where(Order.id == order_id).options(_WITH_ITEMS)
    if user_id is not None:
        stmt = stmt.where(Order.user_id == user_id)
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


def search_orders(
    db: Session, status: str | None, keyword: str | None, page: PageParams
) -> tuple[list[Order], int]:
    stmt = select(Order)
    if status:
        stmt = stmt.where(Order.status == status)
    if keyword:
        stmt = stmt.where(
            or_(
                Order.order_number.icontains(keyword, autoescape=True),
                Order.receiver_name.icontains(keyword, autoescape=True),
            )
        )
    stmt = stmt.order_by(Order.ordered_at.desc(), Order.id.desc()).options(_WITH_ITEMS)
    return paginate(db, stmt, page)


def order_stats(db: Session, user_id: int | None = None) -> tuple[int, int]:
    stmt = select(
        func.count(),
        func.coalesce(func.sum(Order.total_price), 0),
    ).where(Order.status != "CANCELED")
    if user_id is not None:
        stmt = stmt.where(Order.user_id == user_id)
    count, total = db.execute(stmt).one()
    return count, total


def daily_stats(db: Session, since: datetime) -> dict[date, tuple[int, int]]:
    day = func.date(func.timezone("Asia/Seoul", Order.ordered_at))
    stmt = (
        select(day, func.count(), func.sum(Order.total_price))
        .where(Order.ordered_at >= since, Order.status != "CANCELED")
        .group_by(day)
    )
    return {d: (count, total) for d, count, total in db.execute(stmt)}


def has_active_order(db: Session, user_id: int) -> bool:
    stmt = select(
        exists().where(Order.user_id == user_id, Order.status.in_(["PAID", "SHIPPING"]))
    )
    return db.scalar(stmt)
