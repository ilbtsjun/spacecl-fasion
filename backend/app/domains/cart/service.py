from sqlalchemy.orm import Session

from app.core.exceptions import AppError, not_found
from app.domains.cart import repository as repo
from app.domains.cart.models import CartItem
from app.domains.cart.schemas import CartItemIn, CartItemUpdate, CartLine, CartOut, OutfitToCartIn
from app.domains.outfit import repository as outfit_repo
from app.domains.product import repository as product_repo
from app.domains.product.models import ProductOption
from app.domains.product.service import final_price
from app.domains.user.models import User


def _unit_price(option: ProductOption) -> int:
    return final_price(option.product) + option.extra_price


def _is_sold_out(option: ProductOption) -> bool:
    return option.stock == 0 or option.product.status != "ON_SALE"


def _out_of_stock(option: ProductOption) -> AppError:
    return AppError(
        409,
        "OUT_OF_STOCK",
        f"{option.product.name} {option.color}/{option.size}는 {option.stock}개 남았습니다.",
    )


def _line(item: CartItem) -> CartLine:
    option = item.option
    product = option.product
    unit_price = _unit_price(option)

    return CartLine(
        id=item.id,
        product_id=option.product_id,
        product_name=product.name,
        thumbnail_url=product.thumbnail_url,
        color=option.color,
        size=option.size,
        stock=option.stock,
        unit_price=unit_price,
        quantity=item.quantity,
        line_total=unit_price * item.quantity,
        sold_out=_is_sold_out(option),
        outfit_id=item.outfit_id,
    )


def get_cart(db: Session, user: User) -> CartOut:
    cart = repo.get_cart(db, user.id)
    if cart is None:
        return CartOut(items=[], total_price=0, sold_out_count=0)

    lines = [_line(i) for i in repo.list_items(db, cart.id)]

    total_price = sum(l.line_total for l in lines if not l.sold_out)
    sold_out_count = sum(l.sold_out for l in lines)

    return CartOut(items=lines, total_price=total_price, sold_out_count=sold_out_count)


def add_item(db: Session, user: User, body: CartItemIn) -> CartOut:
    options = product_repo.get_options(db, [body.option_id])
    if not options or options[0].product.status == "HIDDEN":
        raise not_found("상품")

    option = options[0]
    cart = repo.get_or_create_cart(db, user.id)
    existing = repo.find_item(db, cart.id, option.id, None)
    new_qty = (existing.quantity if existing else 0) + body.quantity
    if new_qty > option.stock:
        raise _out_of_stock(option)

    if existing:
        existing.quantity = new_qty
    else:
        db.add(CartItem(cart_id=cart.id, option_id=option.id, quantity=new_qty))

    db.commit()
    return get_cart(db, user)


def add_outfit(db: Session, user: User, outfit_id: int, body: OutfitToCartIn) -> CartOut:
    outfit = outfit_repo.get_outfit(db, outfit_id)
    if outfit is None or outfit.user_id != user.id:
        raise not_found("코디")

    options = product_repo.get_options(db, body.option_ids)
    if len(options) != len(outfit.items) or (
        {o.product_id for o in options} != {i.product_id for i in outfit.items}
    ):
        raise AppError(422, "VALIDATION_ERROR", "코디 상품마다 옵션을 하나씩 골라 주세요.")

    cart = repo.get_or_create_cart(db, user.id)
    pending = []
    for o in options:
        existing = repo.find_item(db, cart.id, o.id, outfit.id)
        qty = (existing.quantity if existing else 0) + 1
        if _is_sold_out(o) or qty > o.stock:
            raise _out_of_stock(o)
        pending.append((o, existing))

    for o, existing in pending:
        if existing:
            existing.quantity += 1
        else:
            db.add(CartItem(cart_id=cart.id, option_id=o.id, quantity=1, outfit_id=outfit.id))

    db.commit()
    return get_cart(db, user)


def update_item(db: Session, user: User, item_id: int, body: CartItemUpdate) -> CartOut:
    item = repo.get_item(db, item_id, user.id)
    if item is None:
        raise not_found("장바구니 상품")

    if body.quantity > item.option.stock:
        raise _out_of_stock(item.option)

    item.quantity = body.quantity
    db.commit()
    return get_cart(db, user)


def remove_item(db: Session, user: User, item_id: int) -> CartOut:
    item = repo.get_item(db, item_id, user.id)
    if item is None:
        raise not_found("장바구니 상품")

    db.delete(item)
    db.commit()
    return get_cart(db, user)
