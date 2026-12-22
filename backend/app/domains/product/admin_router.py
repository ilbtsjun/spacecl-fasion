from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.deps import DbSession, get_admin_user
from app.core.pagination import Page, PageParams, page_params
from app.domains.product import service
from app.domains.product.schemas import AdminProductItem, ProductDetail, ProductStatus

router = APIRouter(
    prefix="/api/admin/products",
    tags=["admin"],
    dependencies=[Depends(get_admin_user)],
)


@router.get("", response_model=Page[AdminProductItem])
def list_products(
    db: DbSession,
    page: Annotated[PageParams, Depends(page_params)],
    keyword: Annotated[str | None, Query(max_length=50)] = None,
    category_id: Annotated[int | None, Query(alias="categoryId")] = None,
    status: ProductStatus | None = None,
):
    return service.admin_list(db, keyword, category_id, status, page)


@router.get("/{product_id}", response_model=ProductDetail)
def get_product(product_id: int, db: DbSession):
    return service.get_detail(db, None, product_id, include_hidden=True)
