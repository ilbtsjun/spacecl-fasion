from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.pagination import PageParams, paginate
from app.domains.faq.models import Faq


def list_active(db: Session, category: str | None) -> list[Faq]:
    stmt = select(Faq).where(Faq.is_active)
    if category:
        stmt = stmt.where(Faq.category == category)
    stmt = stmt.order_by(Faq.category, Faq.id)
    return list(db.scalars(stmt))


def search_faqs(db: Session, keyword: str | None, page: PageParams) -> tuple[list[Faq], int]:
    stmt = select(Faq)
    if keyword:
        stmt = stmt.where(Faq.question.icontains(keyword, autoescape=True))
    stmt = stmt.order_by(Faq.id.desc())
    return paginate(db, stmt, page)
