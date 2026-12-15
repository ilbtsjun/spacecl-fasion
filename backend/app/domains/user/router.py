from fastapi import APIRouter

from app.core.deps import CurrentUser
from app.domains.user.schemas import UserMe

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/me", response_model=UserMe)
def get_me(user: CurrentUser):
    return UserMe.model_validate(user)
