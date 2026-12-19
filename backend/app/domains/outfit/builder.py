import itertools
from dataclasses import dataclass

from app.core.options import OCCASION_TAGS, PERSONAL_COLOR_COLORS, SLOT_RATIO
from app.domains.product.models import Product
from app.domains.product.service import final_price
from app.domains.user.models import UserProfile


@dataclass(frozen=True)
class ScoreContext:
    occasion_tags: frozenset[str]
    style_tags: frozenset[str]
    good_colors: frozenset[str]
    avoid_colors: frozenset[str]


def slot_budgets(budget: int, include_outer: bool) -> dict[str, int]:
    return {s: int(budget * r) for s, r in SLOT_RATIO[include_outer].items()}


def make_context(occasion: str, profile: UserProfile | None) -> ScoreContext:
    occasion_tags = frozenset(OCCASION_TAGS[occasion])
    if profile is None:
        return ScoreContext(occasion_tags, frozenset(), frozenset(), frozenset())

    good_colors = PERSONAL_COLOR_COLORS.get(profile.personal_color, set()) | set(
        profile.preferred_colors
    )
    return ScoreContext(
        occasion_tags=occasion_tags,
        style_tags=frozenset(t.name for t in profile.style_tags),
        good_colors=frozenset(good_colors),
        avoid_colors=frozenset(profile.avoid_colors),
    )


def score(product: Product, ctx: ScoreContext, slot_budget: int) -> float:
    tags = {t.name for t in product.style_tags}
    colors = {o.color for o in product.options if o.stock > 0}
    s = 0.0
    if tags & ctx.occasion_tags:
        s += 3
    if tags & ctx.style_tags:
        s += 2
    if colors & ctx.good_colors:
        s += 2
    if colors and colors <= ctx.avoid_colors:
        s -= 3
    # 슬롯 예산에 가까울수록 최대 1점, 동점을 가르는 정도의 비중이다.
    s += max(0.0, 1 - abs(final_price(product) - slot_budget) / slot_budget)

    return round(s, 3)


def pick_candidates(
    products: list[Product], scores: dict[int, float], k: int
) -> list[Product]:
    if k <= 0 or not products:
        return []

    ranked = sorted(products, key=lambda p: (-scores[p.id], p.id))
    picked = ranked[: k - 1]
    rest = ranked[k - 1 :]
    # 점수 상위가 모두 비싸도 예산 안 조합이 나오도록 가장 싼 상품 하나를 남긴다.
    if rest:
        cheapest = min(rest, key=lambda p: (final_price(p), p.id))
        picked.append(cheapest)

    return picked


def best_combination(
    cands: dict[str, list[Product]], scores: dict[int, float], budget: int
) -> dict[str, Product] | None:
    best, best_key = None, None
    for combo in itertools.product(*cands.values()):
        total = sum(final_price(p) for p in combo)
        if total > budget:
            continue
        # 점수가 같으면 예산을 더 쓴 조합을 고른다.
        key = (round(sum(scores[p.id] for p in combo), 3), total)
        if best_key is None or key > best_key:
            best, best_key = combo, key

    return None if best is None else dict(zip(cands, best))


if __name__ == "__main__":
    from types import SimpleNamespace as NS

    def _p(id_, price, tags=(), color="BLACK"):
        return NS(id=id_, price=price, sale_price=None,
                  style_tags=[NS(name=t) for t in tags], options=[NS(color=color, stock=1)])

    ctx = make_context("DAILY", None)
    top = [_p(1, 40000, ["캐주얼"]), _p(2, 20000)]
    bottom = [_p(3, 40000, ["미니멀"]), _p(4, 20000)]
    scores = {p.id: score(p, ctx, 35000) for p in top + bottom}
    assert scores[1] > scores[2]
    # 예산 6만: 태그 상품 둘(8만)은 넘으니 태그 하나 + 싼 것 조합
    combo = best_combination({"TOP": top, "BOTTOM": bottom}, scores, 60000)
    assert combo is not None and {combo["TOP"].id, combo["BOTTOM"].id} in ({1, 4}, {2, 3})
    assert best_combination({"TOP": top, "BOTTOM": bottom}, scores, 30000) is None
    assert [p.id for p in pick_candidates(top, scores, 1)] == [2]
    print("ok")
