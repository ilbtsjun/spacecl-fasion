import argparse
import csv
import io
import json
import math
import random
import zipfile
from collections import Counter
from pathlib import Path

from PIL import Image

from app.core.colors import COLOR_KO
from app.domains.product.service import SIZE_ORDER
from scripts.catalog import (
    ARTICLE_TAGS,
    CATEGORY_TREE,
    COLOR_MAP,
    FABRIC_KO,
    FIT_KO,
    ITEM_KO,
    MEASURE_BASE,
    PATTERN_KO,
    PRICE_RATE,
    SIZES,
    USAGE_KO,
    USAGE_TAGS,
)

ROOT = "fashion-dataset/"
GENDER = {"Men": "M", "Women": "F", "Unisex": "U"}
ARTICLE_TO_SUB = {a: sub for _, _, subs in CATEGORY_TREE for sub, arts, _ in subs for a in arts}


def read_styles(zf: zipfile.ZipFile) -> list[dict]:
    rows = csv.reader(io.StringIO(zf.read(ROOT + "styles.csv").decode("utf-8")))
    header = next(rows)
    last = len(header) - 1
    return [dict(zip(header, r[:last] + [",".join(r[last:])])) for r in rows if r]


def load_candidates(zf: zipfile.ZipFile) -> dict[str, list[dict]]:
    names = set(zf.namelist())
    groups: dict[str, list[dict]] = {}
    for row in read_styles(zf):
        sub = ARTICLE_TO_SUB.get(row["articleType"])
        if (
            sub
            and row["gender"] in GENDER
            and row["baseColour"] in COLOR_MAP
            and row["usage"] in USAGE_TAGS
            and f"{ROOT}images/{row['id']}.jpg" in names
            and f"{ROOT}styles/{row['id']}.json" in names
        ):
            groups.setdefault(sub, []).append(row)
    return groups


def to_krw(inr: int) -> int:
    return math.ceil(inr * PRICE_RATE / 1000) * 1000 - 100


def make_product(zf, row: dict, sub: str, slot: str, rng: random.Random, out: Path) -> dict | None:
    data = json.loads(zf.read(f"{ROOT}styles/{row['id']}.json"))["data"]
    if not data.get("price"):
        return None

    attrs = data.get("articleAttributes") or {}
    color = COLOR_MAP[row["baseColour"]]
    gender = GENDER[row["gender"]]
    usage = row["usage"]
    fit = FIT_KO.get(attrs.get("Fit"))
    pattern = PATTERN_KO.get(attrs.get("Pattern"))
    fabric = FABRIC_KO.get(attrs.get("Fabric"))
    item = ITEM_KO[row["articleType"]]

    name = " ".join(p for p in [data.get("brandName"), fit, pattern, COLOR_KO[color], item] if p)
    description = " ".join(p for p in [fit, pattern, item] if p) + "입니다."
    if fabric:
        description += f" 소재는 {fabric}이며, {USAGE_KO[usage]} 자리에 어울립니다."
    else:
        description += f" {USAGE_KO[usage]} 자리에 어울립니다."

    price = to_krw(data["price"])
    sale_price = None
    discounted = data.get("discountedPrice")
    if discounted and discounted < data["price"] and to_krw(discounted) < price:
        sale_price = to_krw(discounted)

    tags = list(dict.fromkeys([USAGE_TAGS[usage], *ARTICLE_TAGS[row["articleType"]]]))[:3]

    if sub in MEASURE_BASE:
        sizes = SIZES["CLOTHES"][gender]
    elif slot == "SHOES":
        sizes = SIZES["SHOES"][gender]
    else:
        sizes = ["FREE"]
    options = [
        {"color": color, "size": s, "stock": 0 if rng.random() < 0.05 else rng.randint(1, 30)}
        for s in sizes
    ]

    measurements = []
    if sub in MEASURE_BASE:
        offsets = {part: rng.uniform(-1.5, 1.5) for part in MEASURE_BASE[sub]}
        for s in sizes:
            step = SIZE_ORDER.index(s) - SIZE_ORDER.index("M")
            row_m = {"size": s}
            for part, (base, inc) in MEASURE_BASE[sub].items():
                row_m[part] = round(base + inc * step + offsets[part], 1)
            measurements.append(row_m)

    with Image.open(io.BytesIO(zf.read(f"{ROOT}images/{row['id']}.jpg"))) as img:
        img = img.convert("RGB")
        img.thumbnail((600, 800))
        img.save(out / "images" / f"{row['id']}.webp", quality=80)

    return {
        "source_id": int(row["id"]),
        "category": sub,
        "gender": gender,
        "name": name,
        "brand": data.get("brandName") or "",
        "price": price,
        "sale_price": sale_price,
        "description": description,
        "tags": tags,
        "options": options,
        "measurements": measurements,
        "created_days_ago": rng.randint(0, 59),
        "image": f"{row['id']}.webp",
    }


def fill(zf, rows, k: int, sub: str, slot: str, rng: random.Random, out: Path) -> list[dict]:
    result = []
    for row in rows:
        if len(result) >= k:
            break
        product = make_product(zf, row, sub, slot, rng, out)
        if product:
            result.append(product)
    return result


def pick(zf, rows: list[dict], count: int, sub: str, slot: str, rng: random.Random, out: Path) -> list[dict]:
    rows = sorted(rows, key=lambda r: int(r["id"]))
    women = [r for r in rows if r["gender"] == "Women"]
    others = [r for r in rows if r["gender"] != "Women"]
    rng.shuffle(women)
    rng.shuffle(others)
    women_it, others_it = iter(women), iter(others)

    result = fill(zf, women_it, count // 2, sub, slot, rng, out)
    result += fill(zf, others_it, count - len(result), sub, slot, rng, out)
    result += fill(zf, women_it, count - len(result), sub, slot, rng, out)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("zip_path")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="data")
    args = parser.parse_args()

    out = Path(args.out)
    (out / "images").mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)

    products: list[dict] = []
    with zipfile.ZipFile(args.zip_path) as zf:
        candidates = load_candidates(zf)
        for _, slot, subs in CATEGORY_TREE:
            for sub, _, count in subs:
                picked = pick(zf, candidates.get(sub, []), count, sub, slot, rng, out)
                if len(picked) < count:
                    print(f"경고: {sub} {len(picked)}/{count}개")
                products += picked

    with open(out / "products.json", "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=2)

    print(f"상품 {len(products)}개")
    print("하위별:", dict(Counter(p["category"] for p in products)))
    print("성별:", dict(Counter(p["gender"] for p in products)))


if __name__ == "__main__":
    main()
