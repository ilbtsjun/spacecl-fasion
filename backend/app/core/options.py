"""빌더, AI 추천, 챗봇 조건 추출, 프론트 선택지가 같이 쓰는 값."""

from typing import Literal, get_args

Occasion = Literal["DAILY", "DATE", "WORK", "TRAVEL"]
BuildSlot = Literal["TOP", "BOTTOM", "OUTER", "SHOES"]
BodyType = Literal["SLIM", "NORMAL", "CHUBBY", "MUSCULAR"]
PersonalColor = Literal["SPRING_WARM", "SUMMER_COOL", "AUTUMN_WARM", "WINTER_COOL"]

OCCASION_LABELS = {"DAILY": "일상", "DATE": "데이트", "WORK": "출근", "TRAVEL": "여행"}
BODY_TYPE_LABELS = {"SLIM": "마른", "NORMAL": "보통", "CHUBBY": "통통", "MUSCULAR": "근육형"}
SLOT_LABELS = {"TOP": "상의", "BOTTOM": "하의", "OUTER": "아우터", "SHOES": "신발"}
PERSONAL_COLOR_LABELS = {
    "SPRING_WARM": "봄 웜톤",
    "SUMMER_COOL": "여름 쿨톤",
    "AUTUMN_WARM": "가을 웜톤",
    "WINTER_COOL": "겨울 쿨톤",
}

# 태그 이름은 scripts/catalog.py의 STYLE_TAGS와 같아야 점수에 반영된다.
OCCASION_TAGS: dict[str, set[str]] = {
    "DAILY": {"캐주얼", "미니멀", "스트릿"},
    "DATE": {"러블리", "댄디", "클래식"},
    "WORK": {"오피스", "클래식", "미니멀"},
    "TRAVEL": {"아웃도어", "스포티", "캐주얼"},
}
PERSONAL_COLOR_COLORS: dict[str, set[str]] = {
    "SPRING_WARM": {"IVORY", "BEIGE", "YELLOW", "ORANGE", "PINK", "GREEN"},
    "SUMMER_COOL": {"WHITE", "GRAY", "SKYBLUE", "NAVY", "PINK", "PURPLE"},
    "AUTUMN_WARM": {"BEIGE", "BROWN", "KHAKI", "ORANGE", "IVORY"},
    "WINTER_COOL": {"BLACK", "WHITE", "NAVY", "GRAY", "RED", "BLUE"},
}

BUDGET_MIN = 30_000
BUDGET_MAX = 2_000_000
CANDIDATES_PER_SLOT = 5

# 키는 아우터 포함 여부. dict 순서가 빌드 응답의 items 순서가 된다.
SLOT_RATIO: dict[bool, dict[str, float]] = {
    False: {"TOP": 0.35, "BOTTOM": 0.35, "SHOES": 0.30},
    True: {"TOP": 0.25, "BOTTOM": 0.25, "OUTER": 0.30, "SHOES": 0.20},
}

assert set(SLOT_LABELS) == set(get_args(BuildSlot))
assert set(OCCASION_LABELS) == set(get_args(Occasion)) == set(OCCASION_TAGS)
assert set(PERSONAL_COLOR_LABELS) == set(get_args(PersonalColor)) == set(PERSONAL_COLOR_COLORS)
