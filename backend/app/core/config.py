"""앱 설정. 환경 변수와 .env 파일에서 값을 읽는다."""

from functools import lru_cache
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # 필수값: 없으면 앱 시작 시 ValidationError로 멈춘다.
    DATABASE_URL: str
    JWT_SECRET: str

    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_MINUTES: int = 30
    REFRESH_TOKEN_DAYS: int = 14
    RESET_TOKEN_MINUTES: int = 15

    # .env에서는 "http://a,http://b" 같은 쉼표 구분 문자열도 허용한다.
    CORS_ORIGINS: Annotated[list[str], NoDecode] = ["http://localhost:5173"]

    # Claude API (키가 비어 있으면 챗봇은 대체 응답, 코디 추천은 규칙 결과)
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-haiku-5-5"
    LLM_TIMEOUT: int = 60  # 초
    LLM_FIRST_TOKEN_TIMEOUT: int = 10  # 초, 첫 토큰이 이 안에 없으면 대체 응답

    # 메일 (MAIL_USERNAME이 비어 있으면 보내지 않고 로그에 남긴다)
    MAIL_HOST: str = "smtp.gmail.com"
    MAIL_PORT: int = 587
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""

    # SEED 데이터 설정 값
    SEED_PASSWORD: str | None = None

    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_MB: int = 5

    COOKIE_SECURE: bool = False
    API_DOCS: bool = True

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def split_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    """설정 객체를 한 번만 만든다. 테스트에서는 get_settings.cache_clear()를 부른다."""
    return Settings()
