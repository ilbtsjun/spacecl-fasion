from app.core.schemas import CamelModel


class UserMe(CamelModel):
    id: int
    email: str
    nickname: str
    phone: str | None
    address: str | None
    role: str
    provider: str
    has_profile: bool = False
