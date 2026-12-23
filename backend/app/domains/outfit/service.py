from collections.abc import Collection

from sqlalchemy.orm import Session

from app.core.exceptions import AppError, not_found
from app.core.options import (
    BODY_TYPE_LABELS,
    BUDGET_MAX,
    BUDGET_MIN,
    CANDIDATES_PER_SLOT,
    OCCASION_LABELS,
    PERSONAL_COLOR_LABELS,
)
from app.core.pagination import Page, PageParams
from app.domains.outfit import builder
from app.domains.outfit import repository as outfit_repo
from app.domains.outfit.models import Outfit, OutfitItem
from app.domains.outfit.schemas import (
    BuildIn,
    BuildResult,
    OptionItem,
    OptionsOut,
    OutfitIn,
    OutfitItemOut,
    OutfitOut,
    OutfitSummary,
    ReplaceIn,
)
from app.domains.product import repository as product_repo
from app.domains.product.models import Product
from app.domains.product.schemas import ProductListItem
from app.domains.product.service import final_price, genders_for, to_list_item
from app.domains.user import repository as user_repo
from app.domains.user.models import User


def _prepare(
    db: Session, user: User | None, body: BuildIn
) -> tuple[builder.ScoreContext, tuple[str, ...] | None]:
    profile = user_repo.get_profile(db, user.id) if user else None
    ctx = builder.make_context(body.occasion, profile)
    # 요청에 성별이 있으면 프로필보다 우선한다.
    gender = body.gender or (profile.gender if profile else None)
    return ctx, genders_for(gender)


def _get_owned(db: Session, user: User, outfit_id: int) -> Outfit:
    outfit = outfit_repo.get_outfit(db, outfit_id)
    # 남의 코디도 404로 답해 id가 있다는 사실을 알리지 않는다.
    if outfit is None or outfit.user_id != user.id:
        raise not_found("코디")
    return outfit


def _to_out(outfit: Outfit) -> OutfitOut:
    # items 관계에 순서가 없어서 저장 순서로 고정한다.
    items = sorted(outfit.items, key=lambda i: i.id)
    return OutfitOut(
        id=outfit.id,
        title=outfit.title,
        occasion=outfit.occasion,
        budget=outfit.budget,
        total_price=outfit.total_price,
        created_at=outfit.created_at,
        items=[OutfitItemOut(slot=i.slot, product=to_list_item(i.product)) for i in items],
    )


def collect_candidates(
    db: Session,
    ctx: builder.ScoreContext,
    genders: tuple[str, ...] | None,
    budget: int,
    include_outer: bool,
    exclude_ids: Collection[int] = (),
) -> tuple[dict[str, list[Product]], dict[int, float]]:
    cands, scores = {}, {}
    for slot, slot_budget in builder.slot_budgets(budget, include_outer).items():
        # 1.5배 여유: 한 슬롯이 비싸도 다른 슬롯이 싸면 합계는 예산 안에 든다.
        products = product_repo.candidates_for_slot(
            db, slot, int(slot_budget * 1.5), genders, exclude_ids=exclude_ids
        )
        for p in products:
            scores[p.id] = builder.score(p, ctx, slot_budget)
        cands[slot] = builder.pick_candidates(products, scores, CANDIDATES_PER_SLOT)

    return cands, scores


def build(db: Session, user: User | None, body: BuildIn) -> BuildResult:
    ctx, genders = _prepare(db, user, body)
    cands, scores = collect_candidates(db, ctx, genders, body.budget, body.include_outer)

    combo = None
    if all(cands.values()):
        combo = builder.best_combination(cands, scores, body.budget)
    if combo is None:
        raise AppError(
            400, "BUDGET_TOO_LOW", "이 예산으로는 코디를 만들 수 없어요. 예산을 올려 주세요."
        )

    return BuildResult(
        occasion=body.occasion,
        budget=body.budget,
        total_price=sum(final_price(p) for p in combo.values()),
        items=[OutfitItemOut(slot=s, product=to_list_item(p)) for s, p in combo.items()],
    )


def replace_candidates(
    db: Session, user: User | None, body: ReplaceIn
) -> list[ProductListItem]:
    others = [
        p
        for p in product_repo.get_products(db, body.product_ids)
        if p.category.slot != body.slot
    ]
    remaining = body.budget - sum(final_price(p) for p in others)
    if remaining <= 0:
        return []

    ctx, genders = _prepare(db, user, body)
    # OUTER 교체는 include_outer가 False로 와도 아우터 비율로 계산한다.
    include_outer = body.include_outer or body.slot == "OUTER"
    slot_budget = builder.slot_budgets(body.budget, include_outer)[body.slot]
    products = product_repo.candidates_for_slot(
        db, body.slot, remaining, genders, exclude_ids=body.product_ids
    )
    ranked = sorted(products, key=lambda p: (-builder.score(p, ctx, slot_budget), p.id))
    return [to_list_item(p) for p in ranked[:CANDIDATES_PER_SLOT]]


def save(db: Session, user: User, body: OutfitIn) -> OutfitOut:
    ids = [i.product_id for i in body.items]
    products = {p.id: p for p in product_repo.get_products(db, ids)}
    for item in body.items:
        p = products.get(item.product_id)
        if p is None or p.status == "HIDDEN":
            raise not_found("상품")
        if p.category.slot != item.slot:
            raise AppError(422, "VALIDATION_ERROR", "상품과 부위가 맞지 않습니다.")

    # 합계는 클라이언트 값을 믿지 않고 서버가 다시 계산한다.
    outfit = Outfit(
        user_id=user.id,
        title=body.title,
        occasion=body.occasion,
        budget=body.budget,
        total_price=sum(final_price(products[i]) for i in ids),
        items=[OutfitItem(slot=i.slot, product_id=i.product_id) for i in body.items],
    )
    db.add(outfit)
    db.commit()

    return get_mine(db, user, outfit.id)


def get_mine(db: Session, user: User, outfit_id: int) -> OutfitOut:
    return _to_out(_get_owned(db, user, outfit_id))


def list_mine(db: Session, user: User, page: PageParams) -> Page[OutfitSummary]:
    rows, total = outfit_repo.list_by_user(db, user.id, page)
    items = [
        OutfitSummary(
            id=o.id,
            title=o.title,
            occasion=o.occasion,
            budget=o.budget,
            total_price=o.total_price,
            thumbnail_url=(
                min(o.items, key=lambda i: i.id).product.thumbnail_url if o.items else None
            ),
            created_at=o.created_at,
        )
        for o in rows
    ]
    return Page(items=items, total=total, page=page.page, page_size=page.page_size)


def delete(db: Session, user: User, outfit_id: int) -> None:
    # 아이템은 cascade로 함께 지워진다.
    db.delete(_get_owned(db, user, outfit_id))
    db.commit()


def options() -> OptionsOut:
    return OptionsOut(
        occasions=[OptionItem(code=k, label=v) for k, v in OCCASION_LABELS.items()],
        body_types=[OptionItem(code=k, label=v) for k, v in BODY_TYPE_LABELS.items()],
        personal_colors=[
            OptionItem(code=k, label=v) for k, v in PERSONAL_COLOR_LABELS.items()
        ],
        budget_min=BUDGET_MIN,
        budget_max=BUDGET_MAX,
    )
