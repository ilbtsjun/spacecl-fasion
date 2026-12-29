"""챗봇이 답변 근거로 쓰는 데이터 조회(상품은 product 도메인의 ORM 모델, FAQ는 읽기 전용 SQL). 담당: AI.

챗봇은 여기서 돌려준 상품과 FAQ만 답변 근거로 쓴다(LLM이 상품을 지어내지 못하게).
faqs 조회가 실패하면 경고 로그만 남기고 빈 결과를 돌려준다.
"""

import logging
import re

from sqlalchemy import exists, func, or_, select, text
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session, aliased, selectinload

from app.ai.intent import ITEM_SYNONYMS, Conditions
from app.core.options import OCCASION_TAGS, SLOT_RATIO
from app.domains.product.models import Category, Product, ProductOption, ProductStyleTag, StyleTag

logger = logging.getLogger(__name__)

# categories.slot 값
SLOT_BY_CATEGORY = {"상의": "TOP", "하의": "BOTTOM", "아우터": "OUTER", "신발": "SHOES", "액세서리": "ACC"}

# 계절에 어울리지 않는 카테고리(categories.name)는 후보에서 뺀다.
SEASON_EXCLUDE_CATEGORIES = {
    "겨울": ("샌들·슬리퍼", "반바지"),
    "여름": ("니트", "맨투맨·후드", "자켓"),
}

CANDIDATE_LIMIT = 60  # 점수를 매기기 위해 DB에서 읽어 오는 후보 수


def _card(product: Product) -> dict:
    """프론트의 ProductListItem과 같은 키(camelCase)에 category, styleTags를 더한 카드."""
    final = product.sale_price if product.sale_price is not None else product.price
    return {
        "id": product.id,
        "name": product.name,
        "brand": product.brand,
        "price": product.price,
        "salePrice": product.sale_price,
        "finalPrice": final,
        "thumbnailUrl": product.thumbnail_url,
        "status": product.status,
        "category": product.category.name if product.category else None,
        "styleTags": sorted(tag.name for tag in product.style_tags),
    }


def _candidates(
    db: Session,
    c: Conditions,
    *,
    slot: str | None,
    max_price: int | None,
    min_price: int | None,
    exclude_ids: list[int],
) -> list[Product]:
    """조건에 맞는 판매 중이고 재고가 있는 상품 후보(최신순)."""
    price = func.coalesce(Product.sale_price, Product.price)
    parent = aliased(Category)
    stmt = (
        select(Product)
        .join(Category, Category.id == Product.category_id)
        .outerjoin(parent, parent.id == Category.parent_id)
        .where(Product.status == "ON_SALE", Product.id.not_in(exclude_ids))
        .options(selectinload(Product.category), selectinload(Product.style_tags))
    )

    # 옵션이 하나라도 재고가 있어야 한다(색상을 말했으면 그 색상 옵션의 재고).
    in_stock = select(ProductOption.id).where(
        ProductOption.product_id == Product.id, ProductOption.stock > 0
    )
    if c.color:
        in_stock = in_stock.where(ProductOption.color == c.color)
    stmt = stmt.where(exists(in_stock))

    if max_price is not None:
        stmt = stmt.where(price <= max_price)
    if min_price is not None:
        stmt = stmt.where(price >= min_price)

    if slot:
        stmt = stmt.where(or_(Category.slot == slot, parent.slot == slot))

    if c.keyword:
        words = {c.keyword, ITEM_SYNONYMS.get(c.keyword, c.keyword)}
        conds = []
        for word in words:
            like = f"%{word}%"
            conds += [Product.name.ilike(like), Product.brand.ilike(like), Category.name.ilike(like)]
        stmt = stmt.where(or_(*conds))
        if c.keyword == "셔츠":
            stmt = stmt.where(Category.name != "티셔츠")

    if c.season in SEASON_EXCLUDE_CATEGORIES:
        stmt = stmt.where(Category.name.not_in(SEASON_EXCLUDE_CATEGORIES[c.season]))

    if c.gender:
        stmt = stmt.where(Product.gender.in_([c.gender, "U"]))

    if c.style:
        tagged = (
            select(ProductStyleTag.product_id)
            .join(StyleTag, StyleTag.id == ProductStyleTag.style_tag_id)
            .where(StyleTag.name == c.style)
        )
        stmt = stmt.where(Product.id.in_(tagged))

    stmt = stmt.order_by(Product.id.desc()).limit(CANDIDATE_LIMIT)
    return list(db.scalars(stmt))


def _rank(products: list[Product], c: Conditions) -> list[Product]:
    """상황(출근, 데이트 등)에 어울리는 스타일 태그가 많은 상품을 앞에 둔다.

    상황을 말했는데 어울리는 태그가 하나도 없는 상품은 뺀다(근거 없는 추천을 막기 위해).
    """
    if not c.occasion or c.occasion not in OCCASION_TAGS:
        return products
    wanted = OCCASION_TAGS[c.occasion]
    scored = [(len(wanted & {t.name for t in p.style_tags}), p) for p in products]
    scored = [item for item in scored if item[0] > 0]
    scored.sort(key=lambda item: (-item[0], -item[1].id))  # 점수 높은 순, 같으면 최신순
    return [p for _, p in scored]


def search_products(
    db: Session,
    c: Conditions,
    limit: int = 5,
    *,
    outfit: bool = False,
    exclude_ids: list[int] | None = None,
) -> list[dict]:
    """조건에 맞는 상품 카드. 항상 DB에 있는 ON_SALE·재고 있는 상품만 돌려준다.

    가격·분류·품목·색상·성별·스타일은 모두 필수 조건이다(맞는 게 없으면 빈 목록).
    outfit=True이고 부위·품목을 말하지 않았으면 상의, 하의, 신발(가을·겨울엔 아우터 포함)에서
    한 개씩 골라 코디 한 벌을 만든다. 가격 상한이 있으면 core.options.SLOT_RATIO 비율로 나눈다.
    계절은 상품 테이블에 대응 컬럼이 없어, 어울리지 않는 카테고리를 빼는 데만 쓴다(겨울 샌들, 여름 니트 등).
    """
    slot = SLOT_BY_CATEGORY.get(c.category or "")
    exclude_ids = exclude_ids or []

    if outfit and slot is None and not c.keyword:
        with_outer = c.season in ("가을", "겨울")
        ratios = SLOT_RATIO[with_outer]
        picked: list[Product] = []
        for slot_name, ratio in ratios.items():
            cap = int(c.max_price * ratio) if c.max_price is not None else None
            ranked = _rank(
                _candidates(
                    db, c, slot=slot_name, max_price=cap, min_price=None, exclude_ids=exclude_ids
                ),
                c,
            )
            if ranked:
                picked.append(ranked[0])
        return [_card(p) for p in picked]

    ranked = _rank(
        _candidates(
            db, c, slot=slot, max_price=c.max_price, min_price=c.min_price, exclude_ids=exclude_ids
        ),
        c,
    )
    return [_card(p) for p in ranked[:limit]]


def get_product_cards(db: Session, product_ids: list[int]) -> dict[int, dict]:
    """상품 ID로 카드 조회(과거 대화 표시용이라 판매 상태와 무관하게 가져온다)."""
    if not product_ids:
        return {}
    stmt = (
        select(Product)
        .where(Product.id.in_(product_ids))
        .options(selectinload(Product.category), selectinload(Product.style_tags))
    )
    return {p.id: _card(p) for p in db.scalars(stmt)}


# ---------- FAQ ----------

_PARTICLES = "은는이가을를도에의로요"
_STOP = ("어떻게", "얼마", "언제", "알려", "주세요", "가능", "되나요", "있나요", "있어요", "궁금")
# 말버릇처럼 어느 문장에나 들어가는 낱말(통째로 같을 때만 제외). 점수가 엉뚱한 FAQ로 쏠리는 것을 막는다.
_STOP_EXACT = {"싶어", "싶어요", "싶은데", "싶습니다", "하고", "가고", "해요", "할게요", "있어", "없어요", "되요", "돼요"}
_VERB_TAILS = ("하고", "하려고", "할래요", "해주세요")  # "반품하고" -> "반품"


def _query_terms(query: str) -> set[str]:
    terms: set[str] = set()
    for token in re.findall(r"[가-힣A-Za-z0-9]{2,}", query):
        if token in _STOP_EXACT or any(stop in token for stop in _STOP):
            continue
        terms.add(token)
        for tail in _VERB_TAILS:
            if token.endswith(tail) and len(token) - len(tail) >= 2:
                terms.add(token[: -len(tail)])
        if len(token) >= 3 and token[-1] in _PARTICLES:
            terms.add(token[:-1])  # "교환은" -> "교환"
    return terms


def _faq_score(terms: set[str], faq: dict, query: str = "") -> int:
    """질문 +3, 키워드 +3, 답변 +1. (category는 ORDER/RETURN 같은 영어 코드라 점수에 쓰지 않는다.)

    띄어쓰기 없이 쓴 질문("반품하고싶어요")도 찾도록, FAQ 키워드가 질문 안에 들어 있으면 +3을 더한다.
    """
    keywords = " ".join(faq.get("keywords") or [])
    score = 0
    compact = query.replace(" ", "")
    for kw in faq.get("keywords") or []:
        if len(kw) >= 2 and kw in compact:
            score += 3
    for term in terms:
        if term in (faq["question"] or ""):
            score += 3
        if term in keywords:
            score += 3
        if term in (faq["answer"] or ""):
            score += 1
    return score


def _active_faqs(db: Session) -> list[dict]:
    try:
        rows = db.execute(
            text("SELECT question, answer, keywords, category FROM faqs WHERE is_active = true ORDER BY id")
        ).mappings().all()
    except (ProgrammingError, OperationalError):
        db.rollback()  # PostgreSQL은 실패한 쿼리 뒤에 롤백해야 같은 세션을 계속 쓸 수 있다.
        logger.warning("FAQ 조회 실패: faqs 테이블이 없거나 컬럼이 다릅니다.", exc_info=True)
        return []
    return [dict(row) for row in rows]


def suggest_faqs(db: Session, limit: int = 3) -> list[str]:
    """답하지 못했을 때 대신 보여 줄 질문. 분류마다 첫 번째 FAQ를 하나씩 고른다."""
    first_by_category: dict[str, str] = {}
    for faq in _active_faqs(db):
        first_by_category.setdefault(faq["category"], faq["question"])
    return list(first_by_category.values())[:limit]


def search_faqs(db: Session, query: str, limit: int = 3) -> list[dict]:
    """질문과 가장 관련 있는 FAQ(키워드 점수). 나중에 pgvector 검색으로 바꿀 수 있다.

    반환 예: [{"question": "...", "answer": "..."}]. 관련 FAQ가 없으면 빈 목록.
    """
    terms = _query_terms(query)
    if not terms and not query.strip():
        return []
    scored = [(_faq_score(terms, faq, query), faq) for faq in _active_faqs(db)]
    scored = [item for item in scored if item[0] >= 2]
    scored.sort(key=lambda item: -item[0])
    return [{"question": f["question"], "answer": f["answer"]} for _, f in scored[:limit]]
