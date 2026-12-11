"""라우터에서 쓰는 공통 의존성.

사용자 의존성(OptionalUser, CurrentUser, AdminUser)은 인증 도메인을 만들 때 여기에 추가한다.
"""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db

DbSession = Annotated[Session, Depends(get_db)]
