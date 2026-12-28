from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from app.core.schemas import CamelModel
from app.domains.cart.schemas import CartItemIn
from app.domains.user.schemas import PHONE_PATTERN


OrderStatus = Literal["PAID", "SHIPPING", "DELIVERED", "CANCELED"]


class OrderCreate(CamelModel):
    cart_item_ids: list[int] = Field([], max_length=100)
    items: list[CartItemIn] = Field([], max_length=20)
    receiver_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)
    ]
    phone: str = Field(pattern=PHONE_PATTERN)
    address: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    memo: str | None = Field(None, max_length=100)
    save_as_default: bool = False
    expected_total: int | None = None

    @model_validator(mode="after")
    def check_items(self) -> "OrderCreate":
        if bool(self.cart_item_ids) == bool(self.items):
            raise ValueError("장바구니 상품과 바로 구매 상품 중 하나만 보내 주세요.")

        return self


class OrderItemOut(CamelModel):
    id: int
    product_id: int
    product_name: str
    thumbnail_url: str | None
    color: str
    size: str
    unit_price: int
    quantity: int
    line_total: int


class OrderOut(CamelModel):
    id: int
    order_number: str
    status: OrderStatus
    total_price: int
    receiver_name: str
    phone: str
    address: str
    memo: str | None
    ordered_at: datetime
    canceled_at: datetime | None
    items: list[OrderItemOut]


class OrderStatusLogOut(CamelModel):
    from_status: OrderStatus
    to_status: OrderStatus
    actor_nickname: str
    actor_role: str
    created_at: datetime


class AdminOrderOut(OrderOut):
    status_logs: list[OrderStatusLogOut]


class OrderListItem(CamelModel):
    id: int
    order_number: str
    status: OrderStatus
    total_price: int
    ordered_at: datetime
    first_item_name: str
    item_count: int
    thumbnail_url: str | None
    receiver_name: str


class StatusChange(CamelModel):
    status: Literal["SHIPPING", "DELIVERED", "CANCELED"]
