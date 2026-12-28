from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, field_validator, model_validator

from app.core.colors import normalize_color
from app.core.schemas import CamelModel


ProductStatus = Literal["ON_SALE", "SOLD_OUT", "HIDDEN"]
ProductGender = Literal["M", "F", "U"]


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
    gender: str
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


class ProductIn(CamelModel):
    category_id: int
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    brand: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
    gender: ProductGender = "U"
    description: str = Field("", max_length=2000)
    price: int = Field(ge=0)
    sale_price: int | None = Field(None, ge=0)
    style_tag_ids: list[int] = Field(default_factory=list, max_length=5)

    @model_validator(mode="after")
    def check_fields(self) -> "ProductIn":
        if self.sale_price is not None and self.sale_price >= self.price:
            raise ValueError("할인가는 정가보다 작아야 합니다.")
        if len(self.style_tag_ids) != len(set(self.style_tag_ids)):
            raise ValueError("같은 스타일 태그를 두 번 넣을 수 없습니다.")
        return self


class OptionIn(CamelModel):
    color: str
    size: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10)]
    stock: int = Field(ge=0)
    extra_price: int = Field(0, ge=0)
    shoulder: float | None = Field(None, ge=0, le=9999.9)
    chest: float | None = Field(None, ge=0, le=9999.9)
    waist: float | None = Field(None, ge=0, le=9999.9)
    length: float | None = Field(None, ge=0, le=9999.9)

    @field_validator("color")
    @classmethod
    def check_color(cls, v: str) -> str:
        color = normalize_color(v)
        if color is None:
            raise ValueError("알 수 없는 색상입니다.")
        return color


class OptionUpdate(CamelModel):
    stock: int | None = Field(None, ge=0)
    extra_price: int | None = Field(None, ge=0)
    expected_stock: int | None = Field(None, ge=0)

    @model_validator(mode="after")
    def check_fields(self) -> "OptionUpdate":
        if self.stock is None and self.extra_price is None:
            raise ValueError("재고와 추가금액 중 하나는 입력해야 합니다.")
        return self
