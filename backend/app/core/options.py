from typing import Literal, get_args

Occasion = Literal["DAILY", "DATE", "WORK", "TRAVEL"]
BuildSlot = Literal["TOP", "BOTTOM", "OUTER", "SHOES"]
BodyType = Literal["SLIM", "NORMAL", "CHUBBY", "MUSCULAR"]
PersonalColor = Literal["SPRING_WARM", "SUMMER_COOL", "AUTUMN_WARM", "WINTER_COOL"]

OCCASION_LABELS = {"DAILY": "일상", "DATE": "데이트", "WORK": "출근", "TRAVEL": "여행"}
BODY_TYPE_LABELS = {"SLIM": "마른", "NORMAL": "보통", "CHUBBY": "통통", "MUSCULAR": "근육형"}
PERSONAL_COLOR_LABELS = {"SPRING_WARM": "봄 웜톤", "SUMMER_COOL": "여름 쿨톤", "AUTUMN_WARM": "가을 웜톤", "WINTER_COOL": "겨울 쿨톤"}

OCCASION_TAGS = { "DAILY": ["캐주얼", "미니멀", "스트릿"],
                 "DATE": ["러블리", "댄디", "클래식"],
                 "WORK": ["오피스", "클래식", "미니멀"],
                 "TRAVEL": ["아웃도어", "스포티", "캐주얼"]
                 }
PERSONAL_COLOR_COLORS = { "SPRING_WARM": ["IVORY," "BEIGE", "YELLOW", "ORANGE", "PINK", "GREEN"],
                         "SUMMER_COOL": ["WHITE", "GRAY", "SKYBLUE", "NAVY", "PINK", "PURPLE"],
                         "AUTUMN_WARM": ["BEIGE", "BROWN", "KHAKI", "ORANGE", "IVORY"],
                         "WINTER_COOL": ["BLACK", "WHITE", "NAVY", "GRAY", "RED", "BLUE"]
                         }

BUDGET_MIN = 30_000
BUDGET_MAX = 2_000_000
CANDIDATES_PER_SLOT = 5

SLOT_RATIO: dict[bool, dict[str, float]] = {
    False: { "TOP": 0.35, "BOTTOM": 0.35, "SHOES": 0.30},
    True: { "TOP": 0.25, "BOTTOM": 0.25, "OUTER": 0.30, "SHOES": 0.20}
}


assert set(OCCASION_LABELS) == set(get_args(Occasion)) == set(OCCASION_TAGS)
assert set(PERSONAL_COLOR_LABELS) == set(get_args(PersonalColor)) == set(PERSONAL_COLOR_COLORS)
