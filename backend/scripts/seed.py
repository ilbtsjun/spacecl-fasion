"""data/의 시드 데이터를 DB에 넣는다. 여러 번 실행해도 안전하다(이미 있으면 건너뜀).

실행 (backend 폴더): python -m scripts.seed
"""

import json
import random
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.domains.faq.models import Faq
from app.domains.order.models import Order
from app.domains.order.schemas import OrderCreate
from app.domains.order.service import KST, cancel_mine, place_order
from app.domains.product.models import (
    Category,
    Product,
    ProductImage,
    ProductMeasurement,
    ProductOption,
    ProductStyleTag,
    StyleTag,
)
from app.domains.user.models import User, UserProfile, UserStyleTag
from scripts.catalog import CATEGORY_TREE, STYLE_TAGS

DATA_DIR = Path("data")
USERS = [
    ("admin@example.com", "관리자", "ADMIN"),
    ("user1@example.com", "회원1", "USER"),
    ("user2@example.com", "회원2", "USER"),
    ("user3@example.com", "회원3", "USER"),
]
# 사이즈 추천과 빌더를 바로 시연할 수 있게 user1에만 프로필을 넣는다.
USER1_PROFILE = {
    "gender": "M",
    "height": 175,
    "weight": 70,
    "shoe_size": 265,
    "body_type": "NORMAL",
    "personal_color": "SUMMER_COOL",
}
USER1_TAGS = ["캐주얼", "미니멀"]
FAQS = [
    ("ORDER", "주문은 어떻게 하나요?",
     "상품을 장바구니에 담고 주문하기를 누른 뒤 받는 사람, 연락처, 주소를 입력하면 모의 결제로 주문이 완료됩니다.",
     ["주문", "구매", "주문방법"]),
    ("ORDER", "실제로 결제가 되나요?",
     "CoDI는 포트폴리오용 데모 서비스라 결제는 모의로 처리됩니다. 카드번호 같은 결제 정보를 받지 않고, 실제 대금도 청구되지 않습니다.",
     ["결제", "카드", "요금", "청구"]),
    ("ORDER", "주문을 취소하고 싶어요.",
     "마이페이지의 주문 내역에서 취소할 수 있습니다. 결제 완료 상태인 주문만 취소할 수 있고, 배송 중이거나 배송 완료된 주문은 취소할 수 없습니다.",
     ["취소", "주문취소"]),
    ("ORDER", "주문 내역은 어디서 보나요?",
     "마이페이지의 주문 내역에서 볼 수 있습니다. 주문 상태는 결제 완료, 배송 중, 배송 완료, 취소로 표시됩니다.",
     ["주문내역", "주문조회", "주문상태"]),
    ("DELIVERY", "배송은 얼마나 걸리나요?",
     "데모 서비스라 실제로 상품이 배송되지는 않습니다. 주문 상태는 관리자가 배송 중, 배송 완료로 바꿉니다.",
     ["배송", "택배", "도착", "배송기간"]),
    ("DELIVERY", "배송지에 실제 주소를 입력해야 하나요?",
     "아니요. 실제 배송이 없으므로 받는 사람, 연락처, 주소에 가상의 값을 입력해도 됩니다.",
     ["주소", "배송지", "연락처"]),
    ("DELIVERY", "배송비가 있나요?",
     "배송비는 없습니다. 주문 금액은 주문한 상품 가격의 합계입니다.",
     ["배송비", "무료배송"]),
    ("RETURN", "반품이나 교환을 할 수 있나요?",
     "실제로 배송되는 상품이 없어서 반품과 교환 기능은 없습니다. 결제 완료 상태인 주문은 마이페이지에서 취소할 수 있습니다.",
     ["반품", "교환"]),
    ("RETURN", "환불은 어떻게 받나요?",
     "모의 결제라 청구된 금액이 없으므로 환불할 금액도 없습니다. 주문을 취소하면 주문 상태가 취소로 바뀝니다.",
     ["환불", "돈"]),
    ("SIZE", "제 사이즈를 모르겠어요.",
     "마이페이지에 키, 몸무게 같은 신체 정보를 입력하면 상품 상세에서 추천 사이즈와 실측 비교를 볼 수 있습니다.",
     ["사이즈", "치수", "핏", "사이즈추천"]),
    ("SIZE", "사이즈 추천은 정확한가요?",
     "사이즈 추천은 참고용이며 실제 착용감과 다를 수 있습니다. 상품 상세의 실측표도 함께 확인해 주세요.",
     ["사이즈", "정확", "실측"]),
    ("ACCOUNT", "회원 정보는 어디서 바꾸나요?",
     "마이페이지에서 내 정보와 신체 정보, 선호하는 스타일을 바꿀 수 있습니다.",
     ["회원정보", "닉네임", "프로필", "정보수정"]),
    ("ACCOUNT", "탈퇴는 어떻게 하나요?",
     "마이페이지에서 탈퇴를 신청할 수 있습니다. 진행 중인 모의 주문이 있으면 주문을 취소하거나 배송 완료된 뒤에 탈퇴할 수 있습니다.",
     ["탈퇴", "회원탈퇴", "계정삭제"]),
    ("ETC", "CoDI는 어떤 서비스인가요?",
     "AI 코디 추천과 예산 코디를 시연하는 팀 포트폴리오 데모입니다. 실제로 상품을 팔지 않으며, 상품의 브랜드와 제휴하지 않았습니다.",
     ["서비스", "소개", "포트폴리오", "브랜드"]),
    ("ETC", "예산 코디는 어떻게 쓰나요?",
     "예산을 입력하면 상의, 하의, 신발 등을 예산 안에서 조합해 줍니다. 마음에 드는 코디는 저장하거나 장바구니에 한 번에 담을 수 있습니다.",
     ["예산", "코디", "조합", "코디추천"]),
    ("ETC", "챗봇 답변은 정확한가요?",
     "챗봇 답변은 자동으로 만들어져 정확하지 않을 수 있습니다. 주민등록번호, 비밀번호, 금융 정보는 입력하지 마세요.",
     ["챗봇", "AI", "상담"]),
]
ORDER_COUNT = 30


def copy_images() -> int:
    dst = Path(get_settings().UPLOAD_DIR) / "products"
    dst.mkdir(parents=True, exist_ok=True)
    copied = 0
    for f in (DATA_DIR / "images").glob("*.webp"):
        if not (dst / f.name).exists():
            shutil.copy2(f, dst / f.name)
            copied += 1
    return copied


def seed_categories(db: Session) -> None:
    for i, (name, slot, subs) in enumerate(CATEGORY_TREE):
        parent = db.scalar(
            select(Category).where(Category.name == name, Category.parent_id.is_(None))
        )
        if parent is None:
            parent = Category(name=name, slot=slot, sort_order=i)
            db.add(parent)
            db.flush()
        for j, (sub, _, _) in enumerate(subs):
            exists = db.scalar(
                select(Category).where(Category.name == sub, Category.parent_id == parent.id)
            )
            if exists is None:
                db.add(Category(name=sub, slot=slot, parent_id=parent.id, sort_order=j))
    db.commit()


def seed_tags(db: Session) -> None:
    existing = set(db.scalars(select(StyleTag.name)))
    db.add_all([StyleTag(name=t) for t in STYLE_TAGS if t not in existing])
    db.commit()


def seed_products(db: Session) -> None:
    if db.scalar(select(func.count()).select_from(Product)):
        print("상품이 이미 있어 건너뜁니다")
        return

    items = json.loads((DATA_DIR / "products.json").read_text(encoding="utf-8"))
    cats = {
        c.name: c.id
        for c in db.scalars(select(Category).where(Category.parent_id.is_not(None)))
    }
    tags = {t.name: t.id for t in db.scalars(select(StyleTag))}
    now = datetime.now(timezone.utc)

    for item in items:
        if item["category"] not in cats:
            raise ValueError(f"모르는 카테고리: {item['category']}")
        unknown = [t for t in item["tags"] if t not in tags]
        if unknown:
            raise ValueError(f"모르는 태그: {unknown}")

        url = f"/uploads/products/{item['image']}"
        status = "SOLD_OUT" if all(o["stock"] == 0 for o in item["options"]) else "ON_SALE"
        product = Product(
            category_id=cats[item["category"]],
            gender=item["gender"],
            name=item["name"],
            brand=item["brand"],
            description=item["description"],
            price=item["price"],
            sale_price=item["sale_price"],
            status=status,
            thumbnail_url=url,
            created_at=now - timedelta(days=item["created_days_ago"]),
        )
        db.add(product)
        db.flush()

        db.add_all([ProductOption(product_id=product.id, **o) for o in item["options"]])
        db.add_all(
            [ProductMeasurement(product_id=product.id, **m) for m in item["measurements"]]
        )
        db.add_all(
            [ProductStyleTag(product_id=product.id, style_tag_id=tags[t]) for t in item["tags"]]
        )
        db.add(ProductImage(product_id=product.id, image_url=url))

    db.commit()


def seed_users(db: Session, password: str) -> None:
    now = datetime.now(timezone.utc)
    for email, nickname, role in USERS:
        if db.scalar(select(User).where(User.email == email)):
            continue
        user = User(
            email=email,
            password_hash=hash_password(password),
            nickname=nickname,
            role=role,
            terms_agreed_at=now,
        )
        db.add(user)
        db.flush()

        if email == "user1@example.com":
            db.add(UserProfile(user_id=user.id, **USER1_PROFILE))
            # user_style_tags가 user_profiles를 참조하므로 프로필을 먼저 저장한다.
            db.flush()
            tag_ids = db.scalars(select(StyleTag.id).where(StyleTag.name.in_(USER1_TAGS)))
            db.add_all([UserStyleTag(user_id=user.id, style_tag_id=t) for t in tag_ids])
    db.commit()


def seed_faqs(db: Session) -> None:
    if db.scalar(select(func.count()).select_from(Faq)):
        print("FAQ가 이미 있어 건너뜁니다")
        return
    db.add_all(
        [
            Faq(category=c, question=q, answer=a, keywords=k)
            for c, q, a, k in FAQS
        ]
    )
    db.commit()
    
    
def seed_orders(db: Session) -> None:
    if db.scalar(select(func.count()).select_from(Order)):
        print("주문이 이미 있어 건너뜁니다")
        return

    emails = [email for email, _, role in USERS if role == "USER"]
    users = db.scalars(select(User).where(User.email.in_(emails)).order_by(User.id)).all()
    if not users:
        print("시드 회원이 없어 주문은 건너뜁니다")
        return

    rng = random.Random(7)
    options = db.scalars(
        select(ProductOption.id)
        .join(Product)
        .where(Product.status == "ON_SALE", ProductOption.stock >= 20)
        .order_by(ProductOption.id)
    ).all()
    # 앞쪽 상품일수록 많이 팔리게 해서 인기 순위에 차이를 만든다.
    pool = rng.sample(options, 12)
    weights = range(len(pool), 0, -1)

    for n in range(ORDER_COUNT):
        user = users[n % len(users)]
        picked = rng.choices(pool, weights, k=rng.randint(1, 3))
        body = OrderCreate(
            items=[{"option_id": o, "quantity": rng.randint(1, 2)} for o in picked],
            receiver_name=user.nickname,
            phone="010-0000-0000",
            address="서울시 테스트구 시드로 1",
        )
        order = db.get(Order, place_order(db, user, body).id)

        days_ago = 6 - n * 7 // ORDER_COUNT
        ordered_at = datetime.now(KST) - timedelta(days=days_ago, minutes=rng.randint(1, 180))
        order.order_number = f"{ordered_at:%Y%m%d}{order.order_number[8:]}"
        order.ordered_at = ordered_at
        if n % 7 == 3:
            cancel_mine(db, user, order.id)
            order.canceled_at = ordered_at + timedelta(hours=1)
        elif days_ago >= 4:
            order.status = "DELIVERED"
        elif days_ago >= 2:
            order.status = "SHIPPING"
        db.commit()


def main() -> None:
    print(f"이미지 복사 {copy_images()}개")
    with SessionLocal() as db:
        seed_categories(db)
        seed_tags(db)
        seed_products(db)
        seed_faqs(db)

        password = get_settings().SEED_PASSWORD
        if password:
            seed_users(db, password)
        else:
            print("SEED_PASSWORD가 없어 회원은 건너뜁니다")

        seed_orders(db)

        for model in (Category, StyleTag, Product, Faq, User, Order):
            count = db.scalar(select(func.count()).select_from(model))
            print(f"{model.__tablename__}: {count}")


if __name__ == "__main__":
    main()
