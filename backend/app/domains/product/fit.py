from sqlalchemy.orm import Session

from app.core.exceptions import AppError, not_found
from app.domains.product import repository as repo
from app.domains.product.schemas import FitCompareResult
from app.domains.product.service import SIZE_ORDER
from app.domains.user.models import User


# 키·몸무게가 상한 "이하"인 첫 사이즈. 모든 상한을 넘으면 max.
SIZE_TABLE = {
    "M": {
        "height": [(170, "S"), (175, "M"), (180, "L"), (185, "XL")],
        "weight": [(62, "S"), (70, "M"), (78, "L"), (86, "XL")],
        "max": "XXL",
    },
    "F": {
        "height": [(155, "XS"), (160, "S"), (165, "M"), (170, "L")],
        "weight": [(45, "XS"), (50, "S"), (56, "M"), (63, "L")],
        "max": "XL",
    },
}


def _pick(value: int, limits: list[tuple[int, str]], largest: str) -> str:
    for limit, size in limits:
        if value <= limit:
            return size
    return largest


def size_by_body(gender: str, height: int, weight: int) -> str:
    # 성별 N은 남성 표를 쓴다.
    table = SIZE_TABLE["F" if gender == "F" else "M"]
    height_size = _pick(height, table["height"], table["max"])
    weight_size = _pick(weight, table["weight"], table["max"])
    # 작게 입는 것보다 크게 입는 편이 덜 불편해서 큰 쪽을 고른다.
    return max(height_size, weight_size, key=SIZE_ORDER.index)


def nearest_size(target: int, options: dict[str, int]) -> str | None:
    if not options:
        return None
    # 거리가 같으면 큰 쪽.
    return min(options, key=lambda s: (abs(options[s] - target), -options[s]))


def compare_product(db: Session, user: User, product_id: int) -> FitCompareResult:
    product = repo.get_product(db, product_id)
    if product is None:
        raise not_found("상품")

    slot = product.category.slot
    if slot == "ACC":
        raise AppError(
            400, "FIT_NOT_SUPPORTED", "사이즈 추천을 지원하지 않는 상품입니다."
        )

    profile = user.profile
    all_sizes = {o.size for o in product.options}
    sizes = {o.size for o in product.options if o.stock > 0} or all_sizes
    if slot == "SHOES":
        if profile is None or profile.shoe_size is None:
            raise AppError(400, "NO_BODY_INFO", "신발 사이즈를 입력하면 추천해 드려요.")
        recommended = str(profile.shoe_size)
        target = profile.shoe_size
        options = {s: int(s) for s in sizes if s.isdigit()}
        basis = f"평소 신발 {profile.shoe_size} 기준"
    else:
        if profile is None or None in (profile.gender, profile.height, profile.weight):
            raise AppError(
                400, "NO_BODY_INFO", "성별, 키, 몸무게를 입력하면 사이즈를 추천해 드려요."
            )
        recommended = size_by_body(profile.gender, profile.height, profile.weight)
        target = SIZE_ORDER.index(recommended)
        options = {s: SIZE_ORDER.index(s) for s in sizes if s in SIZE_ORDER}
        basis = f"키 {profile.height}cm·몸무게 {profile.weight}kg 기준"

    best = nearest_size(target, options)
    if best is None:
        message = "이 상품은 사이즈 정보가 없어요"
    elif best == recommended:
        message = f"{best} 사이즈를 추천해요 ({basis})"
    else:
        reason = "품절이라" if recommended in all_sizes else "없어서"
        message = f"{recommended} 사이즈가 {reason} 가장 가까운 {best} 사이즈를 추천해요"

    return FitCompareResult(slot=slot, best_size=best, message=message)
