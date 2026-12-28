"""비밀번호 해시와 JWT 토큰."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import get_settings
from app.core.exceptions import AppError

settings = get_settings()


def hash_password(raw: str) -> str:
    """raw는 스키마에서 8~64자, 72바이트 이하로 제한한다(bcrypt 한도)."""
    return bcrypt.hashpw(raw.encode(), bcrypt.gensalt()).decode()


_DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


def verify_password(raw: str, hashed: str | None) -> bool:
    if len(raw.encode()) > 72:
        return False
    # 없는 회원도 같은 시간이 걸리게 해서 가입 여부를 숨긴다.
    matched = bcrypt.checkpw(raw.encode(), (hashed or _DUMMY_HASH).encode())
    return matched and hashed is not None


def create_access_token(user_id: int, role: str, password_hash: str | None) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "fp": password_fingerprint(password_hash),
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str, expected_type: str = "access") -> dict:
    """서명, 만료, 토큰 종류가 맞지 않으면 401 INVALID_TOKEN."""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise AppError(401, "INVALID_TOKEN", "유효하지 않은 토큰입니다.")

    # 재설정 토큰을 로그인에 쓰는 것을 막는다.
    if payload.get("type") != expected_type:
        raise AppError(401, "INVALID_TOKEN", "유효하지 않은 토큰입니다.")
    return payload


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    """DB에는 해시만 저장하고 원문은 쿠키로만 보낸다."""
    return hashlib.sha256(token.encode()).hexdigest()


def password_fingerprint(password_hash: str | None) -> str:
    return hash_token(password_hash or "")[:16]


def create_reset_token(user_id: int, password_hash: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": "reset",
        "fp": password_fingerprint(password_hash),
        "iat": now,
        "exp": now + timedelta(minutes=settings.RESET_TOKEN_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
