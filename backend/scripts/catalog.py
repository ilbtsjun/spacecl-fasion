CATEGORY_TREE: list[tuple[str, str, list[tuple[str, list[str], int]]]] = [
    ("상의", "TOP", [
        ("티셔츠", ["Tshirts"], 30),
        ("셔츠", ["Shirts"], 20),
        ("블라우스·탑", ["Tops"], 15),
        ("니트", ["Sweaters"], 15),
        ("맨투맨·후드", ["Sweatshirts"], 20),
    ]),
    ("하의", "BOTTOM", [
        ("청바지", ["Jeans"], 20),
        ("슬랙스", ["Trousers"], 18),
        ("트레이닝 팬츠", ["Track Pants"], 12),
        ("반바지", ["Shorts"], 10),
        ("스커트", ["Skirts"], 10),
    ]),
    ("아우터", "OUTER", [
        ("자켓", ["Jackets", "Rain Jacket", "Blazers"], 40),
    ]),
    ("신발", "SHOES", [
        ("스니커즈", ["Casual Shoes", "Sports Shoes"], 20),
        ("구두·로퍼", ["Formal Shoes"], 10),
        ("힐·플랫", ["Heels", "Flats"], 10),
        ("샌들·슬리퍼", ["Sandals", "Flip Flops"], 10),
    ]),
    ("액세서리", "ACC", [
        ("가방", ["Handbags", "Backpacks"], 15),
        ("모자", ["Caps"], 10),
        ("벨트·선글라스", ["Belts", "Sunglasses"], 15),
    ]),
]

STYLE_TAGS: list[str] = [
    "캐주얼", "미니멀", "댄디", "러블리", "오피스",
    "클래식", "스포티", "아웃도어", "스트릿", "빈티지",
]

USAGE_TAGS: dict[str, str] = {
    "Casual": "캐주얼",
    "Formal": "오피스",
    "Sports": "스포티",
    "Smart Casual": "댄디",
    "Party": "러블리",
}

ARTICLE_TAGS: dict[str, list[str]] = {
    "Tshirts": ["캐주얼", "스트릿"],
    "Shirts": ["댄디", "오피스"],
    "Tops": ["러블리", "캐주얼"],
    "Sweaters": ["미니멀", "클래식"],
    "Sweatshirts": ["스트릿", "캐주얼"],
    "Jeans": ["캐주얼", "빈티지"],
    "Trousers": ["오피스", "미니멀"],
    "Track Pants": ["스포티"],
    "Shorts": ["캐주얼", "아웃도어"],
    "Skirts": ["러블리"],
    "Jackets": ["댄디", "아웃도어"],
    "Rain Jacket": ["아웃도어"],
    "Blazers": ["오피스", "클래식"],
    "Casual Shoes": ["캐주얼", "스트릿"],
    "Sports Shoes": ["스포티", "아웃도어"],
    "Formal Shoes": ["오피스", "클래식"],
    "Heels": ["러블리", "오피스"],
    "Flats": ["러블리", "미니멀"],
    "Sandals": ["아웃도어", "캐주얼"],
    "Flip Flops": ["캐주얼"],
    "Handbags": ["러블리", "미니멀"],
    "Backpacks": ["캐주얼", "아웃도어"],
    "Caps": ["스트릿", "스포티"],
    "Belts": ["클래식", "미니멀"],
    "Sunglasses": ["스트릿", "캐주얼"],
}

COLOR_MAP: dict[str, str] = {
    "Black": "BLACK",
    "White": "WHITE",
    "Off White": "IVORY",
    "Cream": "IVORY",
    "Grey": "GRAY",
    "Grey Melange": "GRAY",
    "Charcoal": "GRAY",
    "Steel": "GRAY",
    "Silver": "GRAY",
    "Navy Blue": "NAVY",
    "Blue": "BLUE",
    "Turquoise Blue": "BLUE",
    "Beige": "BEIGE",
    "Skin": "BEIGE",
    "Nude": "BEIGE",
    "Tan": "BEIGE",
    "Khaki": "KHAKI",
    "Olive": "KHAKI",
    "Brown": "BROWN",
    "Coffee Brown": "BROWN",
    "Mushroom Brown": "BROWN",
    "Taupe": "BROWN",
    "Rust": "BROWN",
    "Red": "RED",
    "Maroon": "RED",
    "Burgundy": "RED",
    "Pink": "PINK",
    "Peach": "PINK",
    "Rose": "PINK",
    "Magenta": "PINK",
    "Yellow": "YELLOW",
    "Mustard": "YELLOW",
    "Gold": "YELLOW",
    "Purple": "PURPLE",
    "Lavender": "PURPLE",
    "Mauve": "PURPLE",
    "Orange": "ORANGE",
    "Green": "GREEN",
    "Sea Green": "GREEN",
    "Teal": "GREEN",
    "Lime Green": "GREEN",
}

# 상품명·설명에 쓰는 품목 이름. 하위 이름(예: 힐·플랫)보다 구체적이다.
ITEM_KO: dict[str, str] = {
    "Tshirts": "티셔츠",
    "Shirts": "셔츠",
    "Tops": "블라우스",
    "Sweaters": "니트",
    "Sweatshirts": "맨투맨",
    "Jeans": "청바지",
    "Trousers": "슬랙스",
    "Track Pants": "트레이닝 팬츠",
    "Shorts": "반바지",
    "Skirts": "스커트",
    "Jackets": "자켓",
    "Rain Jacket": "레인 자켓",
    "Blazers": "블레이저",
    "Casual Shoes": "스니커즈",
    "Sports Shoes": "운동화",
    "Formal Shoes": "구두",
    "Heels": "힐",
    "Flats": "플랫슈즈",
    "Sandals": "샌들",
    "Flip Flops": "슬리퍼",
    "Handbags": "핸드백",
    "Backpacks": "백팩",
    "Caps": "모자",
    "Belts": "벨트",
    "Sunglasses": "선글라스",
}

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

FIT_KO: dict[str, str] = {
    "Slim Fit": "슬림핏",
    "Regular Fit": "레귤러핏",
    "Skinny Fit": "스키니핏",
    "Loose Fit": "루즈핏",
    "Straight Fit": "스트레이트핏",
}

PATTERN_KO: dict[str, str] = {
    "Striped": "스트라이프",
    "Checked": "체크",
    "Printed": "프린트",
}

FABRIC_KO: dict[str, str] = {
    "Cotton": "면",
    "Polyester": "폴리에스터",
    "Denim": "데님",
    "Wool": "울",
    "Leather": "가죽",
    "Linen": "린넨",
}

USAGE_KO: dict[str, str] = {
    "Casual": "일상",
    "Formal": "출근·격식 있는",
    "Sports": "운동",
    "Smart Casual": "깔끔한 일상",
    "Party": "모임",
}

PRICE_RATE = 25

SIZES: dict[str, dict[str, list[str]]] = {
    "CLOTHES": {
        "M": ["S", "M", "L", "XL", "XXL"],
        "F": ["XS", "S", "M", "L", "XL"],
        "U": ["S", "M", "L", "XL"],
    },
    "SHOES": {
        "M": [str(n) for n in range(250, 295, 5)],
        "F": [str(n) for n in range(220, 265, 5)],
        "U": [str(n) for n in range(230, 285, 5)],
    },
}

MEASURE_BASE: dict[str, dict[str, tuple[float, float]]] = {
    "티셔츠": {"shoulder": (46, 2), "chest": (52, 2.5), "length": (70, 2)},
    "셔츠": {"shoulder": (45, 1.5), "chest": (54, 2.5), "length": (74, 2)},
    "블라우스·탑": {"shoulder": (38, 1.5), "chest": (46, 2.5), "length": (60, 1.5)},
    "니트": {"shoulder": (47, 2), "chest": (55, 2.5), "length": (68, 2)},
    "맨투맨·후드": {"shoulder": (50, 2), "chest": (58, 2.5), "length": (70, 2)},
    "자켓": {"shoulder": (46, 1.5), "chest": (56, 2.5), "length": (72, 2)},
    "청바지": {"waist": (40, 2), "length": (102, 1.5)},
    "슬랙스": {"waist": (39, 2), "length": (102, 1.5)},
    "트레이닝 팬츠": {"waist": (36, 2), "length": (100, 1.5)},
    "반바지": {"waist": (40, 2), "length": (50, 1)},
    "스커트": {"waist": (35, 2), "length": (60, 1)},
}
