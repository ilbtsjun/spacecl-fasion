from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.deps import CurrentUser, DbSession, OptionalUser
from app.core.pagination import Page, PageParams, page_params
from app.domains.outfit import service
from app.domains.outfit.schemas import (
    BuildIn,
    BuildResult,
    OptionsOut,
    OutfitIn,
    OutfitOut,
    OutfitSummary,
    ReplaceIn,
)
from app.domains.product.schemas import ProductListItem


router = APIRouter(prefix="/api/outfits", tags=["outfits"])


@router.get("/options", response_model=OptionsOut)
def get_options():
    return service.options()


@router.post("/build", response_model=BuildResult)
def build(body: BuildIn, user: OptionalUser, db: DbSession):
    return service.build(db, user, body)


@router.post("/replace", response_model=list[ProductListItem])
def replace(body: ReplaceIn, user: OptionalUser, db: DbSession):
    return service.replace_candidates(db, user, body)


@router.post("", response_model=OutfitOut, status_code=201)
def save(body: OutfitIn, user: CurrentUser, db: DbSession):
    return service.save(db, user, body)


@router.get("", response_model=Page[OutfitSummary])
def list_mine(
    user: CurrentUser,
    page: Annotated[PageParams, Depends(page_params)],
    db: DbSession,
):
    return service.list_mine(db, user, page)


@router.get("/{outfit_id}", response_model=OutfitOut)
def get_outfit(outfit_id: int, user: CurrentUser, db: DbSession):
    return service.get_mine(db, user, outfit_id)


@router.delete("/{outfit_id}", status_code=204)
def delete_outfit(outfit_id: int, user: CurrentUser, db: DbSession):
    return service.delete(db, user, outfit_id)
