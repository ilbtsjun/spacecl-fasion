"""챗봇 요청·응답 스키마. CamelModel을 상속한다. 담당: AI."""

from datetime import datetime

from pydantic import Field, field_validator

from app.core.schemas import CamelModel

MAX_MESSAGE_LENGTH = 1000


class SessionResponse(CamelModel):
    id: str  # session_key
    created_at: datetime


class SessionListItem(CamelModel):
    id: str
    title: str
    last_message_at: datetime


class MessageCreateRequest(CamelModel):
    content: str = Field(max_length=MAX_MESSAGE_LENGTH)

    @field_validator("content")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("메시지를 입력해 주세요.")
        return value


class ProductCard(CamelModel):
    """프론트의 ProductListItem과 같은 키에 category, style_tags를 더했다."""

    id: int
    name: str
    brand: str | None = None
    price: int  # 정가
    sale_price: int | None = None
    final_price: int  # 실제 판매가(할인가가 있으면 할인가)
    thumbnail_url: str | None = None
    status: str | None = None
    category: str | None = None
    style_tags: list[str] = []


class MessageResponse(CamelModel):
    id: int
    role: str  # "USER" | "ASSISTANT"
    content: str
    is_failed: bool = False
    created_at: datetime
    products: list[ProductCard] = []


class ChatLogItem(CamelModel):
    session_id: str
    user_id: int | None
    last_message_at: datetime
    message_count: int
    failed_count: int
    question: str | None
    answer: str | None


class ChatLogMessage(CamelModel):
    id: int
    role: str
    content: str
    is_failed: bool
    model_name: str | None
    latency_ms: int | None
    created_at: datetime


class ChatLogDetail(CamelModel):
    session_id: str
    user_id: int | None
    started_at: datetime
    messages: list[ChatLogMessage]
