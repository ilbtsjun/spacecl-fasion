from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.domains.recommendation import service
from app.domains.recommendation.schemas import RecommendIn, RecommendOut


router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.post("/outfits", response_model=RecommendOut)
def recommend(body: RecommendIn, user: CurrentUser, db: DbSession):
    return service.recommend(db, user, body)
