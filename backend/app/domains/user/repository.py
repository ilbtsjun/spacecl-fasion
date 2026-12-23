from datetime import datetime, timezone

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, selectinload

from app.core.pagination import PageParams, paginate
from app.domains.cart.models import Cart
from app.domains.chat.models import ChatSession
from app.domains.order.models import Order
from app.domains.outfit.models import Outfit
from app.domains.product.models import StyleTag
from app.domains.user.models import (
    RefreshToken,
    User,
    UserProfile,
    UserStyleTag,
)


def get_by_email(db: Session, email: str) -> User | None:
    stmt = select(User).where(User.email == email, User.deleted_at.is_(None))
    return db.scalar(stmt)


def get_by_id(db: Session, user_id: int, include_deleted: bool = False) -> User | None:
    user = db.get(User, user_id)
    if user is not None and not include_deleted and user.deleted_at is not None:
        return None
    return user


def get_refresh_token(db: Session, token_hash: str) -> RefreshToken | None:
    stmt = (
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )
    return db.scalar(stmt)


def revoke_all_refresh(db: Session, user_id: int) -> None:
    stmt = (
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    db.execute(stmt)


def get_profile(db: Session, user_id: int) -> UserProfile | None:
    # 세션이 expire_on_commit=False라 이미 읽은 태그 목록을 DB 값으로 덮어쓰게 한다.
    stmt = (
        select(UserProfile)
        .where(UserProfile.user_id == user_id)
        .options(selectinload(UserProfile.style_tags))
        .execution_options(populate_existing=True)
    )
    return db.scalar(stmt)


def replace_style_tags(db: Session, user_id: int, tag_ids: list[int]) -> None:
    db.execute(delete(UserStyleTag).where(UserStyleTag.user_id == user_id))
    db.add_all([UserStyleTag(user_id=user_id, style_tag_id=t) for t in tag_ids])


def count_style_tags(db: Session, tag_ids: list[int]) -> int:
    stmt = select(func.count()).select_from(StyleTag).where(StyleTag.id.in_(tag_ids))
    return db.scalar(stmt)


def ensure_profile(db: Session, user_id: int) -> UserProfile:
    # 첫 저장이 동시에 와도 행은 하나만 생긴다. 뒤 요청은 앞 요청의 커밋을 기다린다.
    stmt = insert(UserProfile).values(user_id=user_id).on_conflict_do_nothing()
    db.execute(stmt)
    return get_profile(db, user_id)


def search_users(db: Session, keyword: str | None, page: PageParams) -> tuple[list[User], int]:
    stmt = select(User)
    if keyword:
        stmt = stmt.where(
            or_(
                User.email.icontains(keyword, autoescape=True),
                User.nickname.icontains(keyword, autoescape=True),
            )
        )
    stmt = stmt.order_by(User.id.desc())
    return paginate(db, stmt, page)


def count_users(db: Session) -> int:
    stmt = select(func.count()).select_from(User).where(User.deleted_at.is_(None))
    return db.scalar(stmt)


def delete_personal_data(db: Session, user_id: int) -> None:
    db.execute(delete(Cart).where(Cart.user_id == user_id))
    db.execute(delete(Outfit).where(Outfit.user_id == user_id))
    db.execute(delete(ChatSession).where(ChatSession.user_id == user_id))
    db.execute(delete(UserProfile).where(UserProfile.user_id == user_id))
    db.execute(
        update(Order)
        .where(Order.user_id == user_id)
        .values(receiver_name="탈퇴회원", phone="", address="", memo=None)
    )
