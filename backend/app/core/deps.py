"""라우터에서 쓰는 공통 의존성."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import decode_token, password_fingerprint
from app.core.database import get_db
from app.domains.user import repository as user_repo
from app.domains.user.models import User


DbSession = Annotated[Session, Depends(get_db)]

bearer = HTTPBearer(auto_error=False)


def get_optional_user(
    db: DbSession,
    cred: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User | None:
    if cred is None:
        return None

    payload = decode_token(cred.credentials, "access")
    user = user_repo.get_by_id(db, int(payload["sub"]))
    if (
        user is None
        or user.suspended_at is not None
        or payload.get("fp") != password_fingerprint(user.password_hash)
    ):
        raise AppError(401, "INVALID_TOKEN", "유효하지 않은 토큰입니다.")
    return user


def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    if user is None:
        raise AppError(401, "AUTH_REQUIRED", "로그인이 필요합니다.")
    return user


def get_admin_user(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != "ADMIN":
        raise AppError(403, "FORBIDDEN", "권한이 없습니다.")
    return user


OptionalUser = Annotated[User | None, Depends(get_optional_user)]
CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(get_admin_user)]
