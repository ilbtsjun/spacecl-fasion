from typing import Literal

from pydantic import Field, field_validator, model_validator

from app.core.colors import normalize_color
from app.core.schemas import CamelModel
from app.domains.product.schemas import StyleTagOut


class UserMe(CamelModel):
    id: int
    email: str
    nickname: str
    phone: str | None
    address: str | None
    role: str
    provider: str
    has_profile: bool = False


class UserUpdate(CamelModel):
    nickname: str | None = Field(None, min_length=2, max_length=20)
    phone: str | None = Field(None, pattern=r"^01[0-9]-?\d{3,4}-?\d{4}$")
    address: str | None = Field(None, max_length=200)

    @field_validator("nickname", mode="before")
    @classmethod
    def strip_nickname(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("nickname")
    @classmethod
    def check_nickname(cls, v: str):
        if v is None:
            raise ValueError("닉네임은 공백일 수 없습니다.")

        return v


class ProfileIn(CamelModel):
    gender: Literal["M", "F", "N"] | None = None
    age_group: Literal["10s", "20s", "30s", "40s+"] | None = None
    style_tag_ids: list[int] = Field(min_length=1, max_length=3)
    preferred_colors: list[str] = Field([], max_length=5)
    avoid_colors: list[str] = Field([], max_length=5)

    @field_validator("style_tag_ids")
    @classmethod
    def remove_duplicate(cls, v: list[int]) -> list[int]:
        return list(dict.fromkeys(v))

    @field_validator("preferred_colors", "avoid_colors")
    @classmethod
    def check_color(cls, v: list[str]) -> list[str]:
        normalized = [normalize_color(c) for c in v]
        if None in normalized:
            raise ValueError("알 수 없는 색상입니다.")
        return list(dict.fromkeys(normalized))

    @model_validator(mode="after")
    def check_prefer_avoid_colors(self) -> "ProfileIn":
        if not set(self.preferred_colors).isdisjoint(self.avoid_colors):
            raise ValueError("같은 색을 선호와 피함에 동시에 넣을 수 없습니다.")
        return self


class ProfileOut(CamelModel):
    gender: str | None
    age_group: str | None
    style_tags: list[StyleTagOut]
    preferred_colors: list[str]
    avoid_colors: list[str]


class BodySizeIn(CamelModel):
    category: Literal["TOP", "BOTTOM", "OUTER", "SHOES"]
    shoulder: float | None = Field(None, gt=0, le=200)
    chest: float | None = Field(None, gt=0, le=200)
    waist: float | None = Field(None, gt=0, le=200)
    length: float | None = Field(None, gt=0, le=200)
    shoe_size: int | None = Field(None, ge=200, le=320)

    @model_validator(mode="after")
    def check_body_size(self) -> "BodySizeIn":
        body_sizes = [self.shoulder, self.chest, self.waist, self.length]
        if self.category == "SHOES":
            if self.shoe_size is None:
                raise ValueError("신발 사이즈를 입력해 주세요.")
            if any(v is not None for v in body_sizes):
                raise ValueError("신발은 신발 사이즈만 입력합니다.")
        else:
            if all(v is None for v in body_sizes):
                raise ValueError("실측을 하나 이상 입력해 주세요.")
            if self.shoe_size is not None:
                raise ValueError("신발 사이즈는 신발에만 입력합니다.")

        return self


class BodySizeOut(CamelModel):
    category: Literal["TOP", "BOTTOM", "OUTER", "SHOES"]
    shoulder: float | None
    chest: float | None
    waist: float | None
    length: float | None
    shoe_size: int | None
