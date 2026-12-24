"""질문 의도 분류와 조건 추출. 규칙 기반이라 LLM 없이도 항상 같은 결과가 나온다. 담당: AI."""

import re
from dataclasses import dataclass, replace
from enum import Enum

from app.core.colors import COLOR_ALIASES, STANDARD_COLORS


class Intent(str, Enum):
    GREETING = "greeting"    # 인사
    RECOMMEND = "recommend"  # 코디·상품 추천
    PRODUCT = "product"      # 특정 상품·카테고리 문의
    POLICY = "policy"        # 배송·교환·반품·결제·적립 등 정책 문의
    OTHER = "other"


@dataclass
class Conditions:
    max_price: int | None = None
    min_price: int | None = None
    category: str | None = None   # 상의·하의·아우터·신발·액세서리(큰 분류)
    keyword: str | None = None    # 청바지, 니트처럼 구체적인 품목 단어
    style: str | None = None      # style_tags.name 과 같은 값(미니멀, 캐주얼 ...)
    occasion: str | None = None   # core.options.Occasion 값(DAILY, DATE, WORK, TRAVEL)
    season: str | None = None     # 봄·여름·가을·겨울 (상품 조회에는 아직 쓰지 않는다)
    color: str | None = None      # core.colors 표준색(BLACK, NAVY ...)
    gender: str | None = None     # "M" | "F"

    def is_empty(self) -> bool:
        return all(v is None for v in self.__dict__.values())


CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "아우터": ("아우터", "자켓", "재킷", "코트", "패딩", "가디건", "점퍼", "집업", "바람막이"),
    "상의": ("상의", "티셔츠", "셔츠", "니트", "맨투맨", "후드", "블라우스", "반팔", "긴팔"),
    "하의": ("하의", "바지", "청바지", "슬랙스", "치마", "스커트", "반바지", "팬츠", "데님"),
    "신발": ("신발", "운동화", "스니커즈", "구두", "부츠", "로퍼", "샌들"),
    "액세서리": ("액세서리", "가방", "모자", "벨트", "목걸이", "시계", "머플러", "양말"),
}

# 사용자가 쓰는 말 -> 이 쇼핑몰 카테고리 이름(categories.name)에 들어 있는 말
ITEM_SYNONYMS: dict[str, str] = {
    "운동화": "스니커즈",
    "재킷": "자켓",
    "치마": "스커트",
    "후드": "후드",
    "맨투맨": "맨투맨",
    "반팔": "티셔츠",
    "긴팔": "티셔츠",
    "블라우스": "블라우스",
    "구두": "구두",
    "로퍼": "구두",
    "샌들": "샌들",
    "벨트": "벨트",
}

# 값은 style_tags.name(scripts/catalog.py의 STYLE_TAGS)과 같아야 한다.
STYLE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "미니멀": ("미니멀", "깔끔", "심플", "단정"),
    "캐주얼": ("캐주얼", "편한", "편안한"),
    "스트릿": ("스트릿", "힙한", "힙합", "오버핏"),
    "오피스": ("오피스룩", "정장", "세미정장", "포멀", "격식"),
    "댄디": ("댄디",),
    "러블리": ("러블리", "사랑스러", "페미닌"),
    "클래식": ("클래식", "고급스러"),
    "스포티": ("스포티", "러닝", "트레이닝", "운동복"),
    "아웃도어": ("아웃도어", "등산", "캠핑"),
    "빈티지": ("빈티지", "레트로"),
}

# 값은 core.options.Occasion
OCCASION_KEYWORDS: dict[str, tuple[str, ...]] = {
    "WORK": ("출근", "회사", "직장", "오피스", "면접"),
    "DATE": ("데이트", "소개팅", "기념일", "결혼식", "하객"),
    "TRAVEL": ("여행", "휴가"),
    "DAILY": ("데일리", "일상", "캠퍼스", "학교", "대학", "수업"),
}

SEASON_KEYWORDS: dict[str, tuple[str, ...]] = {
    "봄": ("봄",),
    "여름": ("여름", "무더위"),
    "가을": ("가을",),
    "겨울": ("겨울", "한파"),
}

GENDER_KEYWORDS: dict[str, tuple[str, ...]] = {
    "M": ("남성", "남자", "남성용", "맨즈"),
    "F": ("여성", "여자", "여성용", "우먼"),
}

POLICY_KEYWORDS = (
    "배송", "택배", "송장", "교환", "반품", "환불", "취소", "결제", "무통장", "쿠폰",
    "적립", "포인트", "회원", "등급", "고객센터", "사이즈표", "세탁", "AS", "a/s",
)
RECOMMEND_KEYWORDS = ("추천", "코디", "어울리", "뭐 입", "뭘 입", "입을", "골라", "스타일링", "조합")
PRODUCT_KEYWORDS = ("가격", "얼마", "재고", "품절", "색상", "컬러", "소재", "사이즈", "있나요", "있어요", "있어?",
                    "옷", "상품", "제품", "브랜드", "신상", "세일", "할인")

_GREETING_RE = re.compile(r"^\s*(안녕|하이|헬로|hello|hi|반가)", re.IGNORECASE)

# 긴 말부터 찾아야 "네이비블루"가 "블루"로 잘리지 않는다.
_COLOR_WORDS = sorted(
    {*COLOR_ALIASES.keys(), *(c.lower() for c in STANDARD_COLORS)}, key=len, reverse=True
)


def _find(text: str, table: dict[str, tuple[str, ...]]) -> str | None:
    for name, words in table.items():
        if any(word in text for word in words):
            return name
    return None


GENERIC_CATEGORY_WORDS = {"아우터", "상의", "하의", "신발", "액세서리"}


def _find_keyword(text: str) -> str | None:
    words = [w for ws in CATEGORY_KEYWORDS.values() for w in ws if w not in GENERIC_CATEGORY_WORDS]
    for word in sorted(words, key=len, reverse=True):
        if word in text:
            return word
    return None


def _find_color(text: str) -> str | None:
    compact = text.replace(" ", "").lower()
    for word in _COLOR_WORDS:
        if word in compact:
            if word.upper() in STANDARD_COLORS:
                return word.upper()
            return COLOR_ALIASES[word]
    return None


def _parse_price(text: str) -> tuple[int | None, int | None]:
    """(최소, 최대) 가격. 못 찾으면 (None, None)."""
    t = text.replace(",", "")

    # "5만원대" -> 50,000 ~ 59,999
    m = re.search(r"(\d+(?:\.\d+)?)\s*만\s*원?\s*대", t)
    if m:
        base = int(float(m.group(1)) * 10000)
        return base, base + 9999

    # "10만원 이하/이내/미만/까지/아래", "3만원 이상/부터"
    m = re.search(r"(\d+(?:\.\d+)?)\s*만\s*원?\s*(이하|이내|미만|까지|아래|안쪽)", t)
    if m:
        return None, int(float(m.group(1)) * 10000)
    m = re.search(r"(\d+(?:\.\d+)?)\s*만\s*원?\s*(이상|부터|넘는)", t)
    if m:
        return int(float(m.group(1)) * 10000), None

    # "50000원 이하", "30000원 이상"
    m = re.search(r"(\d{4,})\s*원?\s*(이하|이내|미만|까지|아래)", t)
    if m:
        return None, int(m.group(1))
    m = re.search(r"(\d{4,})\s*원?\s*(이상|부터)", t)
    if m:
        return int(m.group(1)), None

    # 단독 금액("예산 7만원", "7만원 정도")은 상한으로 본다.
    m = re.search(r"(\d+(?:\.\d+)?)\s*만\s*원", t)
    if m:
        return None, int(float(m.group(1)) * 10000)
    return None, None


def extract_conditions(text: str) -> Conditions:
    min_price, max_price = _parse_price(text)
    return Conditions(
        max_price=max_price,
        min_price=min_price,
        category=_find(text, CATEGORY_KEYWORDS),
        keyword=_find_keyword(text),
        style=_find(text, STYLE_KEYWORDS),
        occasion=_find(text, OCCASION_KEYWORDS),
        season=_find(text, SEASON_KEYWORDS),
        color=_find_color(text),
        gender=_find(text, GENDER_KEYWORDS),
    )


def classify(text: str, conditions: Conditions | None = None) -> Intent:
    if conditions is None:
        conditions = extract_conditions(text)

    stripped = text.strip()
    if len(stripped) <= 15 and _GREETING_RE.match(stripped):
        return Intent.GREETING

    lowered = text.lower()
    is_policy = any(k.lower() in lowered for k in POLICY_KEYWORDS)
    is_recommend = (
        any(k in text for k in RECOMMEND_KEYWORDS)
        or conditions.style is not None
        or conditions.occasion is not None
    )

    if is_policy and not is_recommend:
        return Intent.POLICY
    if is_recommend:
        return Intent.RECOMMEND
    if (
        conditions.category is not None
        or conditions.color is not None
        or conditions.min_price is not None
        or conditions.max_price is not None
        or any(k in text for k in PRODUCT_KEYWORDS)
    ):
        return Intent.PRODUCT
    if is_policy:
        return Intent.POLICY
    return Intent.OTHER


def wants_cheaper(text: str) -> bool:
    return "저렴" in text or "싼" in text.replace("비싼", "")


def wants_others(text: str) -> bool:
    return "다른" in text or "말고" in text


def is_follow_up(text: str, conditions: Conditions, intent: Intent) -> bool:
    """앞 질문의 조건을 이어받아야 뜻이 통하는 질문인지("빨간색은?", "더 싼 걸로 보여줘")."""
    if conditions.category is not None or intent not in (Intent.PRODUCT, Intent.OTHER):
        return False
    return (
        intent is Intent.PRODUCT
        or not conditions.is_empty()
        or wants_cheaper(text)
        or wants_others(text)
    )


def merge_conditions(previous: Conditions, new: Conditions) -> Conditions:
    """앞 질문의 조건에 새로 말한 조건을 덮어쓴다."""
    changed = {k: v for k, v in vars(new).items() if v is not None}
    if new.min_price is not None or new.max_price is not None:
        changed |= {"min_price": new.min_price, "max_price": new.max_price}
    return replace(previous, **changed)


def previous_search(questions: list[str]) -> tuple[Intent, Conditions] | None:
    """이전 질문들(오래된 순)에서 마지막 상품 검색의 의도와 조건. 없으면 None."""
    found = None
    for text in questions:
        conditions = extract_conditions(text)
        intent = classify(text, conditions)
        if found and is_follow_up(text, conditions, intent):
            found = (found[0], merge_conditions(found[1], conditions))
        elif intent in (Intent.RECOMMEND, Intent.PRODUCT):
            found = (intent, conditions)
    return found
