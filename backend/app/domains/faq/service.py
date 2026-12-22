from sqlalchemy.orm import Session

from app.core.exceptions import not_found
from app.core.pagination import Page, PageParams
from app.domains.faq import repository as repo
from app.domains.faq.models import Faq
from app.domains.faq.schemas import AdminFaqOut, FaqIn


def _get(db: Session, faq_id: int) -> Faq:
    faq = db.get(Faq, faq_id)
    if faq is None:
        raise not_found("FAQ")
    return faq


def admin_list(db: Session, keyword: str | None, page: PageParams) -> Page[AdminFaqOut]:
    faqs, total = repo.search_faqs(db, keyword, page)
    items = [AdminFaqOut.model_validate(f) for f in faqs]
    return Page(items=items, total=total, page=page.page, page_size=page.page_size)


def admin_create(db: Session, body: FaqIn) -> Faq:
    faq = Faq(**body.model_dump())
    db.add(faq)
    db.commit()
    return faq


def admin_update(db: Session, faq_id: int, body: FaqIn) -> Faq:
    faq = _get(db, faq_id)
    for key, value in body.model_dump().items():
        setattr(faq, key, value)
    db.commit()
    return faq


def admin_delete(db: Session, faq_id: int) -> None:
    db.delete(_get(db, faq_id))
    db.commit()
