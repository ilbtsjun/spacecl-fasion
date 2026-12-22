from fastapi import APIRouter

from app.core.deps import DbSession
from app.domains.faq import repository as repo
from app.domains.faq.schemas import FaqCategory, FaqOut

router = APIRouter(prefix="/api/faqs", tags=["faqs"])


@router.get("", response_model=list[FaqOut])
def list_faqs(db: DbSession, category: FaqCategory | None = None):
    return repo.list_active(db, category)
