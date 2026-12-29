"""색상 이름 정규화. 상품 시드, 코디 빌더, 챗봇 조건 추출이 모두 normalize_color()를 거친다."""

STANDARD_COLORS = {
    "BLACK", "WHITE", "GRAY", "NAVY", "BLUE", "SKYBLUE", "BEIGE", "BROWN",
    "KHAKI", "GREEN", "RED", "PINK", "YELLOW", "PURPLE", "ORANGE", "IVORY",
}

# 화면과 상품명에 쓰는 한글 색 이름. 상품 시드(scripts/catalog.py)와 AI 추천 이유가 같이 쓴다.
COLOR_KO: dict[str, str] = {
    "BLACK": "블랙",
    "WHITE": "화이트",
    "GRAY": "그레이",
    "NAVY": "네이비",
    "BLUE": "블루",
    "SKYBLUE": "스카이블루",
    "BEIGE": "베이지",
    "BROWN": "브라운",
    "KHAKI": "카키",
    "GREEN": "그린",
    "RED": "레드",
    "PINK": "핑크",
    "YELLOW": "옐로",
    "PURPLE": "퍼플",
    "ORANGE": "오렌지",
    "IVORY": "아이보리",
}
assert set(COLOR_KO) == STANDARD_COLORS

# 키는 소문자·공백 제거 형태
COLOR_ALIASES: dict[str, str] = {
    # BLACK
    "검정": "BLACK", "검정색": "BLACK", "검은색": "BLACK", "검은": "BLACK", "블랙": "BLACK",
    # WHITE
    "흰색": "WHITE", "하양": "WHITE", "하얀색": "WHITE", "하얀": "WHITE", "화이트": "WHITE",
    # GRAY
    "회색": "GRAY", "그레이": "GRAY", "grey": "GRAY", "차콜": "GRAY", "charcoal": "GRAY",
    # NAVY
    "남색": "NAVY", "네이비": "NAVY",
    # BLUE
    "파랑": "BLUE", "파란색": "BLUE", "파란": "BLUE", "블루": "BLUE", "청색": "BLUE",
    # SKYBLUE
    "하늘색": "SKYBLUE", "스카이블루": "SKYBLUE", "연청": "SKYBLUE",
    # BEIGE
    "베이지": "BEIGE", "베이지색": "BEIGE",
    # BROWN
    "갈색": "BROWN", "브라운": "BROWN", "카멜": "BROWN", "camel": "BROWN",
    # KHAKI
    "카키": "KHAKI", "카키색": "KHAKI", "올리브": "KHAKI", "olive": "KHAKI",
    # GREEN
    "초록": "GREEN", "초록색": "GREEN", "녹색": "GREEN", "그린": "GREEN",
    # RED
    "빨강": "RED", "빨간색": "RED", "빨간": "RED", "레드": "RED", "버건디": "RED", "burgundy": "RED",
    # PINK
    "분홍": "PINK", "분홍색": "PINK", "핑크": "PINK",
    # YELLOW
    "노랑": "YELLOW", "노란색": "YELLOW", "노란": "YELLOW", "옐로우": "YELLOW", "옐로": "YELLOW",
    # PURPLE
    "보라": "PURPLE", "보라색": "PURPLE", "퍼플": "PURPLE",
    # ORANGE
    "주황": "ORANGE", "주황색": "ORANGE", "오렌지": "ORANGE",
    # IVORY
    "아이보리": "IVORY", "크림": "IVORY", "cream": "IVORY",
}


def normalize_color(raw: str) -> str | None:
    """"검정", "블랙", "Black" 등을 표준색("BLACK")으로 바꾼다. 모르면 None."""
    key = raw.strip().lower().replace(" ", "")
    if key.upper() in STANDARD_COLORS:
        return key.upper()
    return COLOR_ALIASES.get(key)
