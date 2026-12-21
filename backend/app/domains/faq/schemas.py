from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.core.schemas import CamelModel


FaqCategory = Literal["ORDER", "DELIVERY", "RETURN", "SIZE", "ACCOUNT", "ETC"]


class FaqIn(CamelModel):
    category: FaqCategory
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    keywords: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]]=Field(
        default_factory=list,
        max_length=10,
    )
    is_active: bool = True


class FaqOut(CamelModel):
    id: int
    category: FaqCategory
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class AdminFaqOut(FaqOut):
    keywords: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]]=Field(
            default_factory=list,
            max_length=10,
        )
    is_active: bool = True
