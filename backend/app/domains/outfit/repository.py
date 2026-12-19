from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.pagination import PageParams, paginate
from app.domains.outfit.models import Outfit, OutfitItem


_WITH_ITEMS = selectinload(Outfit.items).selectinload(OutfitItem.product)


def get_outfit(db: Session, outfit_id: int) -> Outfit | None:
    return db.scalar(select(Outfit).where(Outfit.id == outfit_id).options(_WITH_ITEMS))


def list_by_user(
    db: Session, user_id: int, page: PageParams
) -> tuple[list[Outfit], int]:
    stmt = (
        select(Outfit)
        .where(Outfit.user_id == user_id)
        .options(_WITH_ITEMS)
        .order_by(Outfit.created_at.desc(), Outfit.id.desc())
    )
    return paginate(db, stmt, page)
