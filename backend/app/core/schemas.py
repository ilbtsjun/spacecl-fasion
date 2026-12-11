"""모든 요청·응답 스키마의 부모 클래스."""

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """요청은 camelCase와 snake_case를 둘 다 받고, response_model로 내보내면 camelCase로 나간다."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)
