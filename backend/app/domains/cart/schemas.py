from pydantic import Field

from app.core.schemas import CamelModel


class CartItemIn(CamelModel):
    option_id: int
    quantity: int = Field(ge=1, le=99)


class CartItemUpdate(CamelModel):
    quantity: int = Field(ge=1, le=99)


class OutfitToCartIn(CamelModel):
    option_ids: list[int] = Field(min_length=1, max_length=4)


class CartLine(CamelModel):
    id: int
    product_id: int
    product_name: str
    thumbnail_url: str | None
    color: str
    size: str
    unit_price: int
    quantity: int
    line_total: int
    stock: int
    sold_out: bool
    outfit_id: int | None


class CartOut(CamelModel):
    items: list[CartLine]
    total_price: int
    sold_out_count: int
