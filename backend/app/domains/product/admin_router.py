from typing import Annotated

from fastapi import APIRouter, Depends, Query, UploadFile

from app.core.deps import DbSession, get_admin_user
from app.core.pagination import Page, PageParams, page_params
from app.domains.product import service
from app.domains.product.schemas import (
    AdminProductItem,
    OptionIn,
    OptionOut,
    OptionUpdate,
    ProductDetail,
    ProductImageOut,
    ProductIn,
    ProductStatus,
)

router = APIRouter(
    prefix="/api/admin/products",
    tags=["admin"],
    dependencies=[Depends(get_admin_user)],
)

option_router = APIRouter(
    prefix="/api/admin/options",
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


@router.post("", response_model=ProductDetail, status_code=201)
def create_product(body: ProductIn, db: DbSession):
    return service.admin_create(db, body)


@router.put("/{product_id}", response_model=ProductDetail)
def update_product(product_id: int, body: ProductIn, db: DbSession):
    return service.admin_update(db, product_id, body)


@router.delete("/{product_id}", status_code=204)
def hide_product(product_id: int, db: DbSession):
    service.admin_hide(db, product_id)


@router.post("/{product_id}/show", response_model=ProductDetail)
def show_product(product_id: int, db: DbSession):
    return service.admin_show(db, product_id)


@router.post("/{product_id}/options", response_model=OptionOut, status_code=201)
def add_option(product_id: int, body: OptionIn, db: DbSession):
    return service.admin_add_option(db, product_id, body)


@router.post("/{product_id}/images", response_model=ProductImageOut, status_code=201)
def upload_image(product_id: int, file: UploadFile, db: DbSession):
    return service.admin_add_image(db, product_id, file)


@router.delete("/{product_id}/images/{image_id}", status_code=204)
def delete_image(product_id: int, image_id: int, db: DbSession):
    service.admin_delete_image(db, product_id, image_id)


@option_router.patch("/{option_id}", response_model=OptionOut)
def update_option(option_id: int, body: OptionUpdate, db: DbSession):
    return service.admin_update_option(db, option_id, body)
