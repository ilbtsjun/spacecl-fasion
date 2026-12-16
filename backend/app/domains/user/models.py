from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"
    # PostgreSQL은 NULL끼리 겹쳐도 허용해서 (LOCAL, NULL) 여러 명이 가능하다.
    __table_args__ = (UniqueConstraint("provider", "provider_subject"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    nickname: Mapped[str] = mapped_column(String(20))
    phone: Mapped[str | None] = mapped_column(String(20))
    address: Mapped[str | None] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(10), server_default="USER")
    provider: Mapped[str] = mapped_column(String(10), server_default="LOCAL")
    provider_subject: Mapped[str | None] = mapped_column(String(255))
    terms_agreed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    profile: Mapped["UserProfile | None"] = relationship(uselist=False)

    @property
    def has_profile(self) -> bool:
        return self.profile is not None


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class UserProfile(Base, TimestampMixin):
    __tablename__ = "user_profiles"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    gender: Mapped[str | None] = mapped_column(String(1))
    age_group: Mapped[str | None] = mapped_column(String(5))
    preferred_colors: Mapped[list[str]] = mapped_column(
        ARRAY(String(10)), server_default="{}"
    )
    avoid_colors: Mapped[list[str]] = mapped_column(
        ARRAY(String(10)), server_default="{}"
    )
    style_tags: Mapped[list["StyleTag"]] = relationship(secondary="user_style_tags")


class UserStyleTag(Base):
    __tablename__ = "user_style_tags"

    # user_profiles를 가리켜야 UserProfile.style_tags가 이 표로 이어진다.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("user_profiles.user_id", ondelete="CASCADE"), primary_key=True
    )
    style_tag_id: Mapped[int] = mapped_column(
        ForeignKey("style_tags.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class UserBodySize(Base, TimestampMixin):
    __tablename__ = "user_body_sizes"
    __table_args__ = (UniqueConstraint("user_id", "category"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    category: Mapped[str] = mapped_column(String(10))
    shoulder: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    chest: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    waist: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    length: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    shoe_size: Mapped[int | None] = mapped_column()
