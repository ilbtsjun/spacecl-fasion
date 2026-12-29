from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import AppError, not_found
from app.core.masking import mask_email, mask_phone
from app.core.pagination import Page, PageParams
from app.core.security import verify_password
from app.domains.order import repository as order_repo
from app.domains.user import repository as repo
from app.domains.user.models import User
from app.domains.user.schemas import (
    AdminUserDetail,
    AdminUserListItem,
    ProfileIn,
    ProfileOut,
    UserUpdate,
    WithdrawRequest,
)


def _to_admin_item(user: User) -> AdminUserListItem:
    return AdminUserListItem(
        id=user.id,
        email=mask_email(user.email),
        nickname=user.nickname,
        role=user.role,
        created_at=user.created_at,
        is_deleted=user.deleted_at is not None,
        is_suspended=user.suspended_at is not None,
    )


def update_me(db: Session, user: User, body: UserUpdate) -> User:
    data = body.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(user, key, value)
    db.commit()
    return user


def get_profile(db: Session, user: User) -> ProfileOut:
    profile = repo.get_profile(db, user.id)
    if profile is None:
        raise not_found("프로필")

    return ProfileOut.model_validate(profile)


def save_profile(db: Session, user: User, body: ProfileIn) -> ProfileOut:
    if repo.count_style_tags(db, body.style_tag_ids) != len(body.style_tag_ids):
        raise AppError(422, "VALIDATION_ERROR", "없는 스타일 태그가 있습니다.")

    user_profile = repo.ensure_profile(db, user.id)
    for key, value in body.model_dump(exclude={"style_tag_ids"}).items():
        setattr(user_profile, key, value)
    repo.replace_style_tags(db, user.id, body.style_tag_ids)
    db.commit()
    return get_profile(db, user)


def withdraw(db: Session, user: User, body: WithdrawRequest) -> None:
    if not verify_password(body.password, user.password_hash):
        raise AppError(400, "INVALID_PASSWORD", "비밀번호가 올바르지 않습니다.")
    if order_repo.has_active_order(db, user.id):
        raise AppError(409, "INVALID_STATUS", "진행 중인 주문이 있으면 탈퇴할 수 없습니다.")
    repo.delete_personal_data(db, user.id)
    repo.revoke_all_refresh(db, user.id)
    user.email = f"deleted_{user.id}@codi.invalid"
    user.nickname = "탈퇴회원"
    user.phone = None
    user.address = None
    user.password_hash = None
    user.provider_subject = None
    user.deleted_at = datetime.now(timezone.utc)
    db.commit()


def admin_list(db: Session, keyword: str | None, page: PageParams) -> Page[AdminUserListItem]:
    users, total = repo.search_users(db, keyword, page)
    items = [_to_admin_item(u) for u in users]
    return Page(items=items, total=total, page=page.page, page_size=page.page_size)


def admin_get(db: Session, user_id: int) -> AdminUserDetail:
    user = repo.get_by_id(db, user_id, include_deleted=True)
    if user is None:
        raise not_found("회원")

    count, total = order_repo.order_stats(db, user_id)
    return AdminUserDetail(
        **_to_admin_item(user).model_dump(),
        phone=mask_phone(user.phone),
        order_count=count,
        total_spent=total,
    )


def admin_set_suspended(db: Session, user_id: int, suspended: bool) -> AdminUserDetail:
    user = repo.get_by_id(db, user_id)
    if user is None:
        raise not_found("회원")
    if user.role == "ADMIN":
        raise AppError(409, "INVALID_STATUS", "관리자 계정은 정지할 수 없습니다.")

    user.suspended_at = datetime.now(timezone.utc) if suspended else None
    if suspended:
        repo.revoke_all_refresh(db, user.id)
    db.commit()
    return admin_get(db, user_id)
