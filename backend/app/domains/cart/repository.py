from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.domains.cart.models import Cart, CartItem
from app.domains.product.models import ProductOption


def get_cart(db: Session, user_id: int) -> Cart | None:
    return db.scalar(select(Cart).where(Cart.user_id == user_id))


def get_or_create_cart(db: Session, user_id: int) -> Cart:
    # shortcut: 같은 회원이 동시에 처음 담으면 유니크 위반으로 한쪽이 500이 된다,
    # 문제가 되면 ON CONFLICT DO NOTHING으로 바꾼다.
    cart = get_cart(db, user_id)
    if cart is not None:
        return cart

    cart = Cart(user_id=user_id)
    db.add(cart)
    db.flush()  # 서비스가 바로 cart.id를 쓴다.
    return cart


def find_item(db: Session, cart_id: int, option_id: int, outfit_id: int | None) -> CartItem | None:
    # == None은 SQL에서 항상 거짓이라 일반 담기 줄(outfit_id NULL)을 못 찾는다.
    stmt = select(CartItem).where(
        CartItem.cart_id == cart_id,
        CartItem.option_id == option_id,
        CartItem.outfit_id.is_not_distinct_from(outfit_id),
    )
    return db.scalar(stmt)


def list_items(db: Session, cart_id: int) -> list[CartItem]:
    stmt = (
        select(CartItem)
        .where(CartItem.cart_id == cart_id)
        .options(selectinload(CartItem.option).selectinload(ProductOption.product))
        .order_by(CartItem.id)
    )
    return list(db.scalars(stmt))


def get_item(db: Session, item_id: int, user_id: int) -> CartItem | None:
    # 회원 조건으로 조인해 남의 줄은 None이 된다.
    stmt = (
        select(CartItem)
        .join(Cart, CartItem.cart_id == Cart.id)
        .where(CartItem.id == item_id, Cart.user_id == user_id)
        .options(selectinload(CartItem.option).selectinload(ProductOption.product))
    )
    return db.scalar(stmt)
