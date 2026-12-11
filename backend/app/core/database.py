"""DB 엔진, 세션, 모델 공통 부품."""

from collections.abc import Iterator
from datetime import datetime

from sqlalchemy import DateTime, MetaData, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

# commit 뒤에도 객체 값을 응답에 쓸 수 있게 expire_on_commit=False
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# 제약 이름 규칙을 고정해야 Alembic이 제약을 지우거나 바꿀 때 충돌하지 않는다.
NAMING_CONVENTION = {
    "pk": "pk_%(table_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ix": "ix_%(column_0_label)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


def get_db() -> Iterator[Session]:
    """요청 하나 동안 쓰는 세션. commit되지 않은 변경은 close 때 버려진다."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
