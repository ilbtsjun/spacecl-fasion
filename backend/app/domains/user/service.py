from sqlalchemy.orm import Session

from app.core.exceptions import AppError, not_found
from app.domains.user import repository as repo
from app.domains.user.models import User, UserProfile
from app.domains.user.schemas import (
    BodySizeIn,
    BodySizeOut,
    ProfileIn,
    ProfileOut,
    UserUpdate,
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

    user_profile = repo.get_profile(db, user.id)
    if user_profile is None:
        user_profile = UserProfile(user_id=user.id)
        db.add(user_profile)

    user_profile.gender = body.gender
    user_profile.age_group = body.age_group
    user_profile.preferred_colors = body.preferred_colors
    user_profile.avoid_colors = body.avoid_colors
    repo.replace_style_tags(db, user.id, body.style_tag_ids)
    db.commit()
    return get_profile(db, user)


def get_sizes(db: Session, user: User) -> list[BodySizeOut]:
    return [BodySizeOut.model_validate(s) for s in repo.get_sizes(db, user.id)]


def save_sizes(db: Session, user: User, body: list[BodySizeIn]) -> list[BodySizeOut]:
    categories = {s.category: s for s in body}
    for s in categories.values():
        repo.upsert_size(db, user.id, s.model_dump())
    db.commit()
    return get_sizes(db, user)
