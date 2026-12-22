"""AI 코디 추천에 넘길 입력을 DB에서 만든다(빌더와 같은 후보). 시험과 실측용 실행 파일도 겸한다. 담당: AI.

서비스에서는 이 모양대로 후보와 조건을 만들어 outfit_pick.pick_outfits에 넘기면 된다.
쓰는 법(백엔드 폴더, .venv 켠 상태):
    python -m app.ai.outfit_input --user-id 2 --occasion WORK --budget 100000
"""

import argparse
import asyncio
import time

from sqlalchemy.orm import Session

from app.core.options import CANDIDATES_PER_SLOT
from app.domains.outfit import builder
from app.domains.product import repository as product_repo
from app.domains.product.service import final_price, genders_for
from app.domains.user import repository as user_repo


def _card(product, score: float) -> dict:
    return {
        "id": product.id,
        "name": product.name,
        "brand": product.brand,
        "price": final_price(product),
        "styleTags": sorted(t.name for t in product.style_tags),
        "colors": sorted({o.color for o in product.options if o.stock > 0}),
        "score": score,
    }


def load_input(
    db: Session,
    user_id: int | None,
    occasion: str,
    budget: int,
    include_outer: bool = False,
    gender: str | None = None,
) -> tuple[dict[str, list[dict]], dict]:
    """(슬롯별 후보, 사용자 조건)을 돌려준다. 빌더(outfit/service.build)와 같은 방식으로 후보를 고른다."""
    profile = user_repo.get_profile(db, user_id) if user_id else None
    score_ctx = builder.make_context(occasion, profile)
    gender = gender or (profile.gender if profile else None)
    genders = genders_for(gender)

    candidates: dict[str, list[dict]] = {}
    for slot, slot_budget in builder.slot_budgets(budget, include_outer).items():
        products = product_repo.candidates_for_slot(db, slot, int(slot_budget * 1.5), genders)
        scores = {p.id: builder.score(p, score_ctx, slot_budget) for p in products}
        picked = builder.pick_candidates(products, scores, CANDIDATES_PER_SLOT)
        candidates[slot] = [_card(p, scores[p.id]) for p in picked]

    # 개인정보(이메일, 닉네임, 연락처, 주소)와 키, 몸무게, 신발 사이즈는 LLM에 보내지 않는다.
    ctx = {
        "occasion": occasion,
        "budget": budget,
        "includeOuter": include_outer,
        "gender": gender,
        "bodyType": profile.body_type if profile else None,
        "personalColor": profile.personal_color if profile else None,
        "preferredColors": list(profile.preferred_colors) if profile else [],
        "avoidColors": list(profile.avoid_colors) if profile else [],
        "styleTags": sorted(t.name for t in profile.style_tags) if profile else [],
    }
    return candidates, ctx


def _main() -> None:
    from app.ai import outfit_pick
    from app.core.database import SessionLocal

    ap = argparse.ArgumentParser(description="AI 코디 추천 실측")
    ap.add_argument("--user-id", type=int, default=None)
    ap.add_argument("--occasion", default="DAILY", choices=["DAILY", "DATE", "WORK", "TRAVEL"])
    ap.add_argument("--budget", type=int, default=100_000)
    ap.add_argument("--outer", action="store_true")
    ap.add_argument("--timeout", type=float, default=outfit_pick.LLM_TIMEOUT)
    args = ap.parse_args()

    with SessionLocal() as db:
        candidates, ctx = load_input(db, args.user_id, args.occasion, args.budget, args.outer)
        names = {p["id"]: p for cs in candidates.values() for p in cs}

    start = time.perf_counter()
    result = asyncio.run(outfit_pick.pick_outfits(candidates, ctx, timeout=args.timeout))
    elapsed = time.perf_counter() - start

    print(f"source={result['source']}  베스트 선택={result.get('bestBy')}  걸린 시간={elapsed:.1f}초  note={result['note']}")
    if result.get("raw"):
        print("\n[LLM 원문]\n" + result["raw"])
    for i, o in enumerate(result["outfits"], 1):
        print(f"\n[{i}{' 베스트' if i == 1 else ''}] 합계 {o['totalPrice']:,}원")
        for slot, pid in o["items"].items():
            p = names[pid]
            print(f"   {slot:7} {p['name']} ({p['price']:,}원)")
        print(f"   이유: {o['reason']}")


if __name__ == "__main__":
    _main()
