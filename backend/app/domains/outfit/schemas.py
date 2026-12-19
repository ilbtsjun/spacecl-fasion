from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from app.core.options import BUDGET_MAX, BUDGET_MIN, BuildSlot, Occasion
from app.core.schemas import CamelModel
from app.domains.product.schemas import ProductListItem


class BuildIn(CamelModel):
    budget: int = Field(ge=BUDGET_MIN, le=BUDGET_MAX)
    occasion: Occasion
    include_outer: bool = False
    gender: Literal["M", "F"] | None = None


class ReplaceIn(BuildIn):
    slot: BuildSlot
    product_ids: list[int] = Field(max_length=4)


class OutfitItemIn(CamelModel):
    slot: BuildSlot
    product_id: int


class OutfitIn(CamelModel):
    title: str = Field(min_length=1, max_length=50)
    occasion: Occasion
    budget: int = Field(ge=BUDGET_MIN, le=BUDGET_MAX)
    items: list[OutfitItemIn] = Field(min_length=1, max_length=4)

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("제목을 입력해 주세요.")
        return stripped

    @field_validator("items")
    @classmethod
    def check_items(cls, v: list[OutfitItemIn]) -> list[OutfitItemIn]:
        slots = [item.slot for item in v]
        if len(slots) != len(set(slots)):
            raise ValueError("같은 부위를 두 번 넣을 수 없습니다.")
        return v


class OutfitItemOut(CamelModel):
    slot: str
    product: ProductListItem


class BuildResult(CamelModel):
    occasion: Occasion
    budget: int
    total_price: int
    items: list[OutfitItemOut]


class OutfitOut(CamelModel):
    id: int
    title: str
    occasion: Occasion
    budget: int
    total_price: int
    created_at: datetime
    items: list[OutfitItemOut]


class OutfitSummary(CamelModel):
    id: int
    title: str
    occasion: Occasion
    budget: int
    total_price: int
    thumbnail_url: str | None
    created_at: datetime


class OptionItem(CamelModel):
    code: str
    label: str


class OptionsOut(CamelModel):
    occasions: list[OptionItem]
    body_types: list[OptionItem]
    personal_colors: list[OptionItem]
    budget_min: int
    budget_max: int
