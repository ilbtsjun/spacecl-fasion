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
        # 이름이 맞지 않으면 조용히 빠지지 않게 바로 멈춘다.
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

    # 한 번에 commit해서 중간에 실패하면 아무것도 남지 않게 한다.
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

        password = get_settings().SEED_PASSWORD
        if password:
            seed_users(db, password)
        else:
            print("SEED_PASSWORD가 없어 회원은 건너뜁니다")

        seed_orders(db)

        for model in (Category, StyleTag, Product, User, Order):
            count = db.scalar(select(func.count()).select_from(model))
            print(f"{model.__tablename__}: {count}")


if __name__ == "__main__":
    main()
