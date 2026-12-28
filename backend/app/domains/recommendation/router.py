from fastapi import APIRouter, Depends

from app.core.deps import CurrentUser, DbSession
from app.core.rate_limit import user_rate_limit
from app.domains.recommendation import service
from app.domains.recommendation.schemas import RecommendIn, RecommendOut


router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.post(
    "/outfits",
    response_model=RecommendOut,
    dependencies=[Depends(user_rate_limit(10))],
)
def recommend(body: RecommendIn, user: CurrentUser, db: DbSession):
    return service.recommend(db, user, body)
