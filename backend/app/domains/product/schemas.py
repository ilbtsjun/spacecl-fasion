from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator, model_validator

from app.core.colors import normalize_color
from app.core.schemas import CamelModel


ProductStatus = Literal["ON_SALE", "SOLD_OUT", "HIDDEN"]


class ProductSearchParams(CamelModel):
    category_id: int | None = None
    keyword: str | None = Field(None, max_length=50)
    brand: str | None = Field(None, max_length=50)
    min_price: int | None = Field(None, ge=0)
    max_price: int | None = Field(None, ge=0)
    color: str | None = None
    size: str | None = Field(None, max_length=10)
    style_tag_ids: list[int] = []
    sort: Literal["new", "price_asc", "price_desc", "popular"] = "new"

    @field_validator("color")
    @classmethod
    def check_color(cls, v: str | None) -> str | None:
        if v is None:
            return None

        color = normalize_color(v)

        if color is None:
            raise ValueError("알 수 없는 색상입니다.")

        return color

    @model_validator(mode="after")
    def check_price_range(self) -> "ProductSearchParams":
        if (self.min_price is not None and
            self.max_price is not None and
            self.min_price > self.max_price):
            raise ValueError("최소 가격이 최대 가격보다 큽니다.")

        return self


class StyleTagOut(CamelModel):
    id: int
    name: str


class CategoryBrief(CamelModel):
    id: int
    name: str
    slot: str


class CategoryOut(CamelModel):
    id: int
    name: str
    slot: str
    children: list["CategoryOut"] = []


class ProductImageOut(CamelModel):
    id: int
    image_url: str
    sort_order: int


class OptionOut(CamelModel):
    id: int
    color: str
    size: str
    stock: int
    extra_price: int
    sold_out: bool


class MeasurementOut(CamelModel):
    size: str
    shoulder: float | None
    chest: float | None
    waist: float | None
    length: float | None


# TODO(리뷰): 실제 요약으로 교체
class ReviewSummary(CamelModel):
    average: float = 0
    count: int = 0
    fit: dict[str, int] = {}


class ProductListItem(CamelModel):
    id: int
    name: str
    brand: str
    price: int
    sale_price: int | None
    final_price: int
    thumbnail_url: str | None
    status: str
    is_wished: bool = False  # TODO(찜): 실제 찜 여부로 교체


class ProductDetail(ProductListItem):
    description: str
    category: CategoryBrief
    images: list[ProductImageOut]
    options: list[OptionOut]
    measurements: list[MeasurementOut]
    style_tags: list[StyleTagOut]
    review_summary: ReviewSummary = ReviewSummary()


class FitCompareResult(CamelModel):
    slot: str
    best_size: str | None
    message: str


class AdminProductItem(CamelModel):
    id: int
    name: str
    brand: str
    category_name: str
    price: int
    sale_price: int | None
    status: ProductStatus
    thumbnail_url: str | None
    total_stock: int
    created_at: datetime
