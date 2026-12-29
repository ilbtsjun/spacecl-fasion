import secrets
from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import AppError, not_found
from app.core.pagination import Page, PageParams
from app.domains.cart import repository as cart_repo
from app.domains.order import repository as order_repo
from app.domains.order.models import Order, OrderItem, OrderStatusLog
from app.domains.order.schemas import (
    AdminOrderOut,
    OrderCreate,
    OrderItemOut,
    OrderListItem,
    OrderOut,
    OrderStatusLogOut,
)
from app.domains.product import repository as product_repo
from app.domains.product.service import option_price, out_of_stock
from app.domains.user.models import User


KST = timezone(timedelta(hours=9))

ALLOWED_TRANSITIONS = {
    "PAID": {"SHIPPING", "CANCELED"},
    "SHIPPING": {"DELIVERED"},
}


def _order_number() -> str:
    return f"{datetime.now(KST):%Y%m%d}-{secrets.token_hex(4).upper()}"


def _to_out(order: Order) -> OrderOut:
    items = [
        OrderItemOut(
            id=item.id,
            product_id=item.product_id,
            product_name=item.product_name,
            thumbnail_url=item.product.thumbnail_url,
            color=item.color,
            size=item.size,
            unit_price=item.unit_price,
            quantity=item.quantity,
            line_total=item.unit_price * item.quantity,
        )
        for item in order.items
    ]

    return OrderOut(
        id=order.id,
        order_number=order.order_number,
        status=order.status,
        total_price=order.total_price,
        receiver_name=order.receiver_name,
        phone=order.phone,
        address=order.address,
        memo=order.memo,
        ordered_at=order.ordered_at,
        canceled_at=order.canceled_at,
        items=items,
    )


def _to_admin_out(order: Order) -> AdminOrderOut:
    logs = [
        OrderStatusLogOut(
            from_status=log.from_status,
            to_status=log.to_status,
            actor_nickname=log.actor.nickname,
            actor_role=log.actor.role,
            created_at=log.created_at,
        )
        for log in order.status_logs
    ]
    return AdminOrderOut(**_to_out(order).model_dump(), status_logs=logs)


def _to_page(orders: list[Order], total: int, page: PageParams) -> Page[OrderListItem]:
    items = [
        OrderListItem(
            id=o.id,
            order_number=o.order_number,
            status=o.status,
            total_price=o.total_price,
            ordered_at=o.ordered_at,
            first_item_name=o.items[0].product_name,
            item_count=len(o.items),
            thumbnail_url=o.items[0].product.thumbnail_url,
            receiver_name=o.receiver_name,
        )
        for o in orders
    ]

    return Page(items=items, total=total, page=page.page, page_size=page.page_size)


def _set_status(order: Order, new_status: str, actor: User) -> None:
    order.status_logs.append(
        OrderStatusLog(actor_id=actor.id, from_status=order.status, to_status=new_status)
    )
    order.status = new_status


def _cancel(db: Session, order: Order, actor: User) -> None:
    qty = {i.option_id: i.quantity for i in order.items}
    options = product_repo.lock_options(db, qty)
    for o in options:
        o.stock += qty[o.id]
    product_repo.refresh_sold_out(db, {o.product_id for o in options})

    _set_status(order, "CANCELED", actor)
    order.canceled_at = datetime.now(KST)


def place_order(db: Session, user: User, body: OrderCreate) -> OrderOut:
    if body.cart_item_ids:
        lines = cart_repo.get_items_by_ids(db, body.cart_item_ids, user.id)
        if len(lines) != len(set(body.cart_item_ids)):
            raise not_found("장바구니 상품")
    else:
        lines = body.items

    qty = Counter()
    for line in lines:
        qty[line.option_id] += line.quantity

    options = product_repo.lock_options(db, qty)
    if len(options) != len(qty) or any(o.product.status == "HIDDEN" for o in options):
        raise not_found("상품")
    for o in options:
        if o.stock < qty[o.id]:
            raise out_of_stock(o)

    total_price = sum(option_price(o) * qty[o.id] for o in options)
    if body.expected_total is not None and body.expected_total != total_price:
        raise AppError(
            409, "PRICE_CHANGED", "주문 금액이 바뀌었습니다. 주문서로 돌아가 다시 확인해 주세요."
        )

    order = Order(
        order_number=_order_number(),
        user_id=user.id,
        status="PAID",
        total_price=total_price,
        receiver_name=body.receiver_name,
        phone=body.phone,
        address=body.address,
        memo=body.memo,
        items=[
            OrderItem(
                product_id=o.product_id,
                option_id=o.id,
                product_name=o.product.name,
                color=o.color,
                size=o.size,
                unit_price=option_price(o),
                quantity=qty[o.id],
            )
            for o in options
        ],
    )
    db.add(order)

    for o in options:
        o.stock -= qty[o.id]
    product_repo.refresh_sold_out(db, {o.product_id for o in options})

    if body.cart_item_ids:
        cart_repo.delete_items(db, body.cart_item_ids)

    if body.save_as_default:
        user.phone = body.phone
        user.address = body.address

    db.commit()

    return _to_out(order)


def get_mine(db: Session, user: User, order_id: int) -> OrderOut:
    order = order_repo.get_order(db, order_id, user.id)
    if order is None:
        raise not_found("주문")

    return _to_out(order)


def list_mine(db: Session, user: User, status: str | None, page: PageParams) -> Page[OrderListItem]:
    orders, total = order_repo.list_by_user(db, user.id, status, page)
    return _to_page(orders, total, page)


def cancel_mine(db: Session, user: User, order_id: int) -> OrderOut:
    order = order_repo.get_order(db, order_id, user.id, for_update=True)
    if order is None:
        raise not_found("주문")
    if order.status != "PAID":
        raise AppError(409, "INVALID_STATUS", "결제 완료 상태의 주문만 취소할 수 있습니다.")

    _cancel(db, order, user)
    db.commit()

    return _to_out(order)


def admin_list(
    db: Session, status: str | None, keyword: str | None, page: PageParams
) -> Page[OrderListItem]:
    orders, total = order_repo.search_orders(db, status, keyword, page)
    return _to_page(orders, total, page)


def admin_get(db: Session, order_id: int) -> AdminOrderOut:
    order = order_repo.get_order(db, order_id)
    if order is None:
        raise not_found("주문")

    return _to_admin_out(order)


def admin_change_status(
    db: Session, admin: User, order_id: int, new_status: str
) -> AdminOrderOut:
    order = order_repo.get_order(db, order_id, for_update=True)
    if order is None:
        raise not_found("주문")
    if new_status not in ALLOWED_TRANSITIONS.get(order.status, set()):
        raise AppError(409, "INVALID_STATUS", "바꿀 수 없는 주문 상태입니다.")

    if new_status == "CANCELED":
        _cancel(db, order, admin)
    else:
        _set_status(order, new_status, admin)
    db.commit()

    return _to_admin_out(order)
