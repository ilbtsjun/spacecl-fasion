from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.deps import CurrentUser, DbSession, OptionalUser
from app.core.pagination import Page, PageParams, page_params
from app.domains.product import fit, service
from app.domains.product import repository as repo
from app.domains.product.schemas import (
    CategoryOut,
    FitCompareResult,
    ProductDetail,
    ProductListItem,
    ProductSearchParams,
    StyleTagOut,
)


router = APIRouter(prefix="/api", tags=["products"])


@router.get("/products", response_model=Page[ProductListItem])
def list_products(
    params: Annotated[ProductSearchParams, Query()],
    page: Annotated[PageParams, Depends(page_params)],
    user: OptionalUser,
    db: DbSession,
):
    return service.list_products(db, user, params, page)


# /products/{product_id}보다 먼저 선언해야 popular, for-you가 product_id로 해석되지 않는다.
@router.get("/products/popular", response_model=list[ProductListItem])
def popular_products(
    user: OptionalUser,
    db: DbSession,
    limit: int = Query(8, ge=1, le=20),
):
    return service.popular(db, user, limit)


@router.get("/products/for-you", response_model=list[ProductListItem])
def products_for_you(
    user: OptionalUser,
    db: DbSession,
    limit: int = Query(8, ge=1, le=20),
):
    return service.for_you(db, user, limit)


@router.get("/products/{product_id}", response_model=ProductDetail)
def get_product(product_id: int, user: OptionalUser, db: DbSession):
    return service.get_detail(db, user, product_id)


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: DbSession):
    return service.category_tree(db)


@router.get("/style-tags", response_model=list[StyleTagOut])
def list_style_tags(db: DbSession):
    return repo.list_style_tags(db)


@router.get("/products/{product_id}/fit", response_model=FitCompareResult)
def fit_compare(product_id: int, user: CurrentUser, db: DbSession):
    return fit.compare_product(db, user, product_id)
