"""챗봇 테이블: ChatSession, ChatMessage, ChatMessageProduct (ERD 기준). 담당: AI."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, false, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    # 비회원이면 NULL. 회원이 탈퇴해 행이 지워져도 대화 기록은 남도록 SET NULL
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    # 프론트에 내려주는 세션 ID(추측하기 어려운 UUID). API의 sessionId가 이 값이다.
    session_key: Mapped[str] = mapped_column(
        String(64), unique=True, default=lambda: str(uuid.uuid4())
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="ChatMessage.id"
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("chat_sessions.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(10))  # "USER" | "ASSISTANT"
    content: Mapped[str] = mapped_column(Text)
    is_failed: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    model_name: Mapped[str | None] = mapped_column(String(100))
    latency_ms: Mapped[int | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    session: Mapped[ChatSession] = relationship(back_populates="messages")


class ChatMessageProduct(Base):
    """답변 아래에 보여주는 상품 카드."""

    __tablename__ = "chat_message_products"

    message_id: Mapped[int] = mapped_column(
        ForeignKey("chat_messages.id", ondelete="CASCADE"), primary_key=True
    )
    # 상품은 지우지 않고 HIDDEN으로 숨기므로 ondelete를 두지 않는다.
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    display_order: Mapped[int] = mapped_column(server_default="0")
