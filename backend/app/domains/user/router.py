from fastapi import APIRouter, Depends, Response

from app.core.deps import CurrentUser, DbSession
from app.core.rate_limit import rate_limit
from app.domains.auth.router import clear_refresh_cookie
from app.domains.user import service
from app.domains.user.schemas import ProfileIn, ProfileOut, UserMe, UserUpdate, WithdrawRequest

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


@router.delete("/me", status_code=204, dependencies=[Depends(rate_limit(10))])
def withdraw(
    body: WithdrawRequest, user: CurrentUser, response: Response, db: DbSession
) -> None:
    service.withdraw(db, user, body)
    clear_refresh_cookie(response)
