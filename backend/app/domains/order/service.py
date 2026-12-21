import secrets
from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import not_found
from app.domains.cart import repository as cart_repo
from app.domains.order.models import Order, OrderItem
from app.domains.order.schemas import OrderCreate, OrderItemOut, OrderOut
from app.domains.product import repository as product_repo
from app.domains.product.service import option_price, out_of_stock
from app.domains.user.models import User


KST = timezone(timedelta(hours=9))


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

    order = Order(
        order_number=_order_number(),
        user_id=user.id,
        status="PAID",
        total_price=sum(option_price(o) * qty[o.id] for o in options),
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
