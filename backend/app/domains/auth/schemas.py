import re

from pydantic import EmailStr, Field, field_validator

from app.core.schemas import CamelModel


class SignupRequest(CamelModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=64)
    nickname: str = Field(min_length=2, max_length=20)
    terms_agreed: bool

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        if not (re.search(r"[A-Za-z]", v) and re.search(r"\d", v)):
            raise ValueError("영문과 숫자를 모두 포함해야 합니다.")
        if len(v.encode()) > 72:
            raise ValueError("비밀번호가 너무 깁니다.")
        return v

    @field_validator("nickname", mode="before")
    @classmethod
    def strip_nickname(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("terms_agreed")
    @classmethod
    def check_terms(cls, v: bool) -> bool:
        if not v:
            raise ValueError("약관에 동의해야 합니다.")
        return v


class LoginRequest(CamelModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=64)


class AuthUser(CamelModel):
    id: int
    nickname: str
    role: str
    has_profile: bool = False


class TokenResponse(CamelModel):
    access_token: str
    user: AuthUser
