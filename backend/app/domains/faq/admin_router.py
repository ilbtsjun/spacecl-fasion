from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.deps import DbSession, get_admin_user
from app.core.pagination import Page, PageParams, page_params
from app.domains.faq import service
from app.domains.faq.schemas import AdminFaqOut, FaqIn

router = APIRouter(
    prefix="/api/admin/faqs",
    tags=["admin"],
    dependencies=[Depends(get_admin_user)],
)


@router.get("", response_model=Page[AdminFaqOut])
def list_faqs(
    db: DbSession,
    page: Annotated[PageParams, Depends(page_params)],
    keyword: Annotated[str | None, Query(max_length=50)] = None,
):
    return service.admin_list(db, keyword, page)


@router.post("", response_model=AdminFaqOut, status_code=201)
def create_faq(body: FaqIn, db: DbSession):
    return service.admin_create(db, body)


@router.put("/{faq_id}", response_model=AdminFaqOut)
def update_faq(faq_id: int, body: FaqIn, db: DbSession):
    return service.admin_update(db, faq_id, body)


@router.delete("/{faq_id}", status_code=204)
def delete_faq(faq_id: int, db: DbSession):
    service.admin_delete(db, faq_id)
