from sqlalchemy.orm import Session

from app.ai import outfit_input, outfit_pick
from app.core.exceptions import AppError
from app.domains.outfit.schemas import OutfitItemOut
from app.domains.product import repository as product_repo
from app.domains.product.service import to_list_item
from app.domains.recommendation.schemas import RecommendedOutfit, RecommendIn, RecommendOut
from app.domains.user.models import User


def recommend(db: Session, user: User, body: RecommendIn) -> RecommendOut:
    candidates, ctx = outfit_input.load_input(
        db,
        user.id,
        body.occasion,
        body.budget,
        body.include_outer,
        body.gender,
        body.exclude_product_ids,
    )
    # LLM을 기다리는 동안 DB 연결을 붙잡지 않는다.
    db.close()

    result = outfit_pick.pick_outfits_sync(candidates, ctx)
    if not result["outfits"]:
        raise AppError(
            400, "BUDGET_TOO_LOW", "이 예산으로는 코디를 만들 수 없어요. 예산을 올려 주세요."
        )

    ids = {pid for o in result["outfits"] for pid in o["items"].values()}
    products = {p.id: p for p in product_repo.get_products(db, ids)}
    outfits = [
        RecommendedOutfit(
            total_price=o["totalPrice"],
            reason=o["reason"],
            items=[
                OutfitItemOut(slot=slot, product=to_list_item(products[pid]))
                for slot, pid in o["items"].items()
            ],
        )
        for o in result["outfits"]
    ]

    return RecommendOut(
        source=result["source"],
        occasion=body.occasion,
        budget=body.budget,
        outfits=outfits,
    )
