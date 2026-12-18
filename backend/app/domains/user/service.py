from sqlalchemy.orm import Session

from app.core.exceptions import AppError, not_found
from app.domains.user import repository as repo
from app.domains.user.models import User
from app.domains.user.schemas import ProfileIn, ProfileOut, UserUpdate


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

