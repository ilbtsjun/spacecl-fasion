from typing import Literal

from pydantic import Field

from app.core.options import Occasion
from app.core.schemas import CamelModel
from app.domains.outfit.schemas import BuildIn, OutfitItemOut


class RecommendIn(BuildIn):
    exclude_product_ids: list[int] = Field([], max_length=50)


class RecommendedOutfit(CamelModel):
    total_price: int
    reason: str
    items: list[OutfitItemOut]


class RecommendOut(CamelModel):
    source: Literal["AI", "RULE"]
    occasion: Occasion
    budget: int
    outfits: list[RecommendedOutfit]
