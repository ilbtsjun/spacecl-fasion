from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.domains.user import service
from app.domains.user.schemas import ProfileIn, ProfileOut, UserMe, UserUpdate

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/me", response_model=UserMe)
def get_me(user: CurrentUser):
    return UserMe.model_validate(user)


@router.patch("/me", response_model=UserMe)
def update_me(body: UserUpdate, user: CurrentUser, db: DbSession):
    return UserMe.model_validate(service.update_me(db, user, body))


@router.get("/me/profile", response_model=ProfileOut)
def get_profile(user: CurrentUser, db: DbSession):
    return service.get_profile(db, user)


@router.put("/me/profile", response_model=ProfileOut)
def save_profile(body: ProfileIn, user: CurrentUser, db: DbSession):
    return service.save_profile(db, user, body)

