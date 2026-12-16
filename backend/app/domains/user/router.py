from typing import Annotated

from fastapi import APIRouter, Body

from app.core.deps import CurrentUser, DbSession
from app.domains.user import service
from app.domains.user.schemas import (
    BodySizeIn,
    BodySizeOut,
    ProfileIn,
    ProfileOut,
    UserMe,
    UserUpdate,
)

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


@router.get("/me/sizes", response_model=list[BodySizeOut])
def get_sizes(user: CurrentUser, db: DbSession):
    return service.get_sizes(db, user)


@router.put("/me/sizes", response_model=list[BodySizeOut])
def save_sizes(
    body: Annotated[list[BodySizeIn], Body(min_length=1, max_length=4)],
    user: CurrentUser,
    db: DbSession,
):
    return service.save_sizes(db, user, body)
