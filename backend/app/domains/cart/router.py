from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.domains.cart import service
from app.domains.cart.schemas import CartItemIn, CartItemUpdate, CartOut, OutfitToCartIn


router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("", response_model=CartOut)
def get_cart(user: CurrentUser, db: DbSession):
    return service.get_cart(db, user)


@router.post("/items", response_model=CartOut, status_code=201)
def add_item(body: CartItemIn, user: CurrentUser, db: DbSession):
    return service.add_item(db, user, body)


@router.post("/outfits/{outfit_id}", response_model=CartOut, status_code=201)
def add_outfit(outfit_id: int, body: OutfitToCartIn, user: CurrentUser, db: DbSession):
    return service.add_outfit(db, user, outfit_id, body)


@router.patch("/items/{item_id}", response_model=CartOut)
def update_item(item_id: int, body: CartItemUpdate, user: CurrentUser, db: DbSession):
    return service.update_item(db, user, item_id, body)


@router.delete("/items/{item_id}", response_model=CartOut)
def remove_item(item_id: int, user: CurrentUser, db: DbSession):
    return service.remove_item(db, user, item_id)
