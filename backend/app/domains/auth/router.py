from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response

from app.core.config import get_settings
from app.core.deps import DbSession
from app.core.exceptions import AppError
from app.core.rate_limit import rate_limit
from app.domains.auth import service
from app.domains.auth.schemas import (
    AuthUser,
    LoginRequest,
    SignupRequest,
    TokenResponse,
)
from app.domains.user.models import User
from app.domains.user.schemas import UserMe

router = APIRouter(prefix="/api/auth", tags=["auth"])
settings = get_settings()
REFRESH_COOKIE = "refresh_token"


def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        REFRESH_COOKIE,
        token,
        max_age=settings.REFRESH_TOKEN_DAYS * 86400,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        path="/api/auth",
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(REFRESH_COOKIE, path="/api/auth")


def _token_response(access: str, user: User) -> TokenResponse:
    return TokenResponse(
        access_token=access,
        user=AuthUser(
            id=user.id,
            nickname=user.nickname,
            role=user.role,
            has_profile=user.has_profile,
        ),
    )


@router.post(
    "/signup",
    status_code=201,
    response_model=UserMe,
    dependencies=[Depends(rate_limit(5))],
)
def signup(body: SignupRequest, db: DbSession):
    user = service.signup(db, body)
    return UserMe.model_validate(user)


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(rate_limit(10))])
def login(body: LoginRequest, response: Response, db: DbSession):
    access, refresh, user = service.login(db, body)
    set_refresh_cookie(response, refresh)
    return _token_response(access, user)


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    response: Response,
    db: DbSession,
    refresh_token: Annotated[str | None, Cookie()] = None,
):
    if refresh_token is None:
        raise AppError(401, "REFRESH_INVALID", "다시 로그인해 주세요.")
    access, new_raw, user = service.rotate_refresh(db, refresh_token)
    set_refresh_cookie(response, new_raw)
    return _token_response(access, user)


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    db: DbSession,
    refresh_token: Annotated[str | None, Cookie()] = None,
) -> None:
    if refresh_token is not None:
        service.logout(db, refresh_token)
        clear_refresh_cookie(response)
