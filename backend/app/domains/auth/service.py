from datetime import datetime, timedelta, timezone

from fastapi import BackgroundTasks
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.rate_limit import limiter
from app.core.security import (
    create_access_token,
    create_reset_token,
    decode_token,
    hash_password,
    hash_token,
    new_refresh_token,
    password_fingerprint,
    verify_password,
)
from app.domains.auth import reset_code
from app.domains.auth.mailer import send_reset_mail
from app.domains.auth.schemas import (
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetVerify,
    SignupRequest,
)
from app.domains.user import repository as user_repo
from app.domains.user.models import RefreshToken, User

settings = get_settings()
limit_reset_mail = limiter(3, 600)


def signup(db: Session, body: SignupRequest) -> User:
    now = datetime.now(timezone.utc)
    email = body.email.lower()
    if user_repo.get_by_email(db, email) is not None:
        raise AppError(409, "EMAIL_TAKEN", "이미 가입된 이메일입니다.")
    user = User(
        email=email,
        password_hash=hash_password(body.password),
        nickname=body.nickname,
        role="USER",
        provider="LOCAL",
        terms_agreed_at=now,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "EMAIL_TAKEN", "이미 가입된 이메일입니다.")

    db.refresh(user)
    return user


def login(db: Session, body: LoginRequest) -> tuple[str, str, User]:
    user = user_repo.get_by_email(db, body.email.lower())
    if not verify_password(body.password, user.password_hash if user else None):
        raise AppError(401, "INVALID_CREDENTIALS", "이메일 또는 비밀번호가 올바르지 않습니다.")
    if user.suspended_at is not None:
        raise AppError(403, "SUSPENDED", "이용이 정지된 계정입니다. 관리자에게 문의해 주세요.")

    access, refresh = issue_tokens(db, user)
    return access, refresh, user


def issue_tokens(db: Session, user: User) -> tuple[str, str]:
    now = datetime.now(timezone.utc)
    access = create_access_token(user.id, user.role, user.password_hash)
    raw = new_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw),
            expires_at=now + timedelta(days=settings.REFRESH_TOKEN_DAYS),
        )
    )
    db.commit()
    return access, raw


def rotate_refresh(db: Session, raw: str) -> tuple[str, str, User]:
    now = datetime.now(timezone.utc)
    row = user_repo.get_refresh_token(db, hash_token(raw))
    if row is None:
        raise _refresh_invalid()

    if row.revoked_at is not None:
        if now - row.revoked_at < timedelta(seconds=10):
            raise _refresh_invalid()
        user_repo.revoke_all_refresh(db, row.user_id)
        db.commit()
        raise _refresh_invalid()

    if row.expires_at < now:
        raise _refresh_invalid()

    user = user_repo.get_by_id(db, row.user_id)
    if user is None or user.suspended_at is not None:
        raise _refresh_invalid()

    row.revoked_at = now
    access, new_raw = issue_tokens(db, user)
    return access, new_raw, user


def logout(db: Session, raw: str) -> None:
    now = datetime.now(timezone.utc)
    row = user_repo.get_refresh_token(db, hash_token(raw))
    if row is not None and row.revoked_at is None:
        row.revoked_at = now
        db.commit()


def send_reset_code(db: Session, email: str, background_tasks: BackgroundTasks) -> None:
    email = email.lower()
    limit_reset_mail(email)
    user = user_repo.get_by_email(db, email)
    if user is None or user.password_hash is None:
        return
    code = reset_code.issue_code(user.email)
    background_tasks.add_task(send_reset_mail, user.email, code)


def verify_reset_code(db: Session, body: PasswordResetVerify) -> str:
    email = body.email.lower()
    if not reset_code.check_code(email, body.code):
        raise _reset_code_invalid()
    user = user_repo.get_by_email(db, email)
    if user is None or user.password_hash is None:
        raise _reset_code_invalid()
    return create_reset_token(user.id, user.password_hash)


def reset_password(db: Session, body: PasswordResetConfirm) -> None:
    try:
        payload = decode_token(body.reset_token, "reset")
    except AppError:
        raise _reset_token_invalid()
    user = user_repo.get_by_id(db, int(payload["sub"]))
    if user is None or user.password_hash is None:
        raise _reset_token_invalid()
    if payload["fp"] != password_fingerprint(user.password_hash):
        raise _reset_token_invalid()
    user.password_hash = hash_password(body.new_password)
    user_repo.revoke_all_refresh(db, user.id)
    db.commit()


def _refresh_invalid() -> AppError:
    return AppError(401, "REFRESH_INVALID", "다시 로그인해 주세요.")


def _reset_code_invalid() -> AppError:
    return AppError(400, "INVALID_RESET_CODE", "인증번호가 올바르지 않거나 만료되었습니다.")


def _reset_token_invalid() -> AppError:
    return AppError(400, "INVALID_RESET_TOKEN", "다시 인증해 주세요.")
