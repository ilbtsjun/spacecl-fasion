from collections.abc import Collection

from sqlalchemy import case, delete, exists, func, or_, select, update
from sqlalchemy.orm import Session, selectinload

from app.core.pagination import PageParams, paginate
from app.domains.order.models import Order, OrderItem
from app.domains.product.models import (
    Category,
    Product,
    ProductImage,
    ProductMeasurement,
    ProductOption,
    ProductStyleTag,
    StyleTag,
)
from app.domains.product.schemas import ProductSearchParams, ProductStatus

# shortcut: 상품마다 order_items를 훑는다, 주문이 수만 건이 되면 product_id 인덱스를 추가한다.
_SOLD = (
    select(func.coalesce(func.sum(OrderItem.quantity), 0))
    .join(Order, OrderItem.order_id == Order.id)
    .where(OrderItem.product_id == Product.id, Order.status != "CANCELED")
    .correlate(Product)
    .scalar_subquery()
)


def search_products(
    db: Session, params: ProductSearchParams, page: PageParams
) -> tuple[list[Product], int]:
    price_expr = func.coalesce(Product.sale_price, Product.price)
    stmt = select(Product).where(Product.status != "HIDDEN")

    if params.category_id:
        children = select(Category.id).where(Category.parent_id == params.category_id)
        stmt = stmt.where(
            or_(
                Product.category_id == params.category_id,
                Product.category_id.in_(children),
            )
        )

    if params.keyword:
        name = Product.name.icontains(params.keyword, autoescape=True)
        brand = Product.brand.icontains(params.keyword, autoescape=True)
        stmt = stmt.where(or_(name, brand))

    if params.brand:
        stmt = stmt.where(Product.brand == params.brand)

    if params.min_price is not None:
        stmt = stmt.where(price_expr >= params.min_price)

    if params.max_price is not None:
        stmt = stmt.where(price_expr <= params.max_price)

    if params.color or params.size:
        option = select(ProductOption.id).where(
            ProductOption.product_id == Product.id,
            ProductOption.stock > 0,
        )
        if params.color:
            option = option.where(ProductOption.color == params.color)
        if params.size:
            option = option.where(ProductOption.size == params.size)
        stmt = stmt.where(exists(option))

    if params.style_tag_ids:
        tagged = select(ProductStyleTag.product_id).where(
            ProductStyleTag.style_tag_id.in_(params.style_tag_ids)
        )
        stmt = stmt.where(Product.id.in_(tagged))

    if params.sort == "price_asc":
        stmt = stmt.order_by(price_expr.asc(), Product.id.desc())
    elif params.sort == "price_desc":
        stmt = stmt.order_by(price_expr.desc(), Product.id.desc())
    elif params.sort == "popular":
        stmt = stmt.order_by(_SOLD.desc(), Product.created_at.desc(), Product.id.desc())
    else:
        stmt = stmt.order_by(Product.created_at.desc(), Product.id.desc())

    return paginate(db, stmt, page)


def get_product(db: Session, product_id: int, include_hidden: bool = False) -> Product | None:
    stmt = select(Product).where(Product.id == product_id).options(
        selectinload(Product.category),
        selectinload(Product.images),
        selectinload(Product.options),
        selectinload(Product.measurements),
        selectinload(Product.style_tags),
    )

    if not include_hidden:
        stmt = stmt.where(Product.status != "HIDDEN")

    return db.scalar(stmt)


def popular_products(db: Session, limit: int) -> list[Product]:
    stmt = select(Product).where(Product.status == "ON_SALE").order_by(
        _SOLD.desc(),
        Product.created_at.desc(),
        Product.id.desc(),
    ).limit(limit)

    return list(db.scalars(stmt))


def list_categories(db: Session) -> list[Category]:
    stmt = select(Category).order_by(
        Category.parent_id.nulls_first(),
        Category.sort_order,
        Category.id,
    )

    return list(db.scalars(stmt))


def list_style_tags(db: Session) -> list[StyleTag]:
    stmt = select(StyleTag).order_by(StyleTag.id)

    return list(db.scalars(stmt))


def candidates_for_slot(
    db: Session,
    slot: str,
    max_price: int,
    genders: Collection[str] | None,
    exclude_ids: Collection[int] = (),
) -> list[Product]:
    # shortcut: 슬롯 후보를 전부 읽어 파이썬에서 점수를 매긴다, 상품이 수천 개가 되면 점수 일부를 SQL로 옮긴다.
    price_expr = func.coalesce(Product.sale_price, Product.price)
    stmt = (
        select(Product)
        .join(Category, Product.category_id == Category.id)
        .where(
            Category.slot == slot,
            Product.status == "ON_SALE",
            price_expr <= max_price,
        )
    )

    if genders:
        stmt = stmt.where(Product.gender.in_(genders))

    if exclude_ids:
        stmt = stmt.where(Product.id.not_in(exclude_ids))

    # ON_SALE이어도 옵션 재고가 모두 0일 수 있다.
    in_stock = select(ProductOption.id).where(
        ProductOption.product_id == Product.id, ProductOption.stock > 0
    )
    stmt = (
        stmt.where(exists(in_stock))
        .options(selectinload(Product.style_tags), selectinload(Product.options))
        .order_by(Product.id)
    )

    return list(db.scalars(stmt))


def products_for_you(
    db: Session,
    tag_ids: Collection[int],
    good_colors: Collection[str],
    avoid_colors: Collection[str],
    genders: Collection[str] | None,
    limit: int,
) -> list[Product]:
    def has_option(color_filter):
        return exists(
            select(ProductOption.id).where(
                ProductOption.product_id == Product.id,
                ProductOption.stock > 0,
                color_filter,
            )
        )

    tag_count = (
        select(func.count())
        .where(
            ProductStyleTag.product_id == Product.id,
            ProductStyleTag.style_tag_id.in_(tag_ids),
        )
        .correlate(Product)
        .scalar_subquery()
    )
    has_good_color = has_option(ProductOption.color.in_(good_colors))
    score = tag_count * 2 + case((has_good_color, 1), else_=0)
    rank = func.row_number().over(
        partition_by=Category.slot,
        order_by=(score.desc(), Product.created_at.desc(), Product.id.desc()),
    )

    ranked = (
        select(Product.id, score.label("score"), rank.label("rank"))
        .join(Category, Product.category_id == Category.id)
        .where(
            Product.status == "ON_SALE",
            tag_count > 0,
            has_option(ProductOption.color.not_in(avoid_colors)),
        )
    )
    if genders:
        ranked = ranked.where(Product.gender.in_(genders))
    ranked = ranked.subquery()

    stmt = (
        select(Product)
        .join(ranked, ranked.c.id == Product.id)
        .order_by(ranked.c.rank, ranked.c.score.desc(), Product.id.desc())
        .limit(limit)
    )

    return list(db.scalars(stmt))


def get_products(db: Session, ids: Collection[int]) -> list[Product]:
    # HIDDEN도 돌려준다, 거를지는 서비스가 정한다.
    if not ids:
        return []

    stmt = select(Product).where(Product.id.in_(ids)).options(selectinload(Product.category))

    return list(db.scalars(stmt))


def get_options(db: Session, ids: Collection[int]) -> list[ProductOption]:
    if not ids:
        return []

    stmt = (
        select(ProductOption)
        .where(ProductOption.id.in_(ids))
        .options(selectinload(ProductOption.product))
    )

    return list(db.scalars(stmt))


def lock_options(db: Session, ids: Collection[int]) -> list[ProductOption]:
    stmt = (
        select(ProductOption)
        .where(ProductOption.id.in_(ids))
        .order_by(ProductOption.id)
        .options(selectinload(ProductOption.product))
        .with_for_update(of=ProductOption, key_share=True)
        .execution_options(populate_existing=True)
    )

    return list(db.scalars(stmt))


def refresh_sold_out(db: Session, product_ids: Collection[int]) -> None:
    db.flush()
    db.execute(
        select(Product.id)
        .where(Product.id.in_(product_ids))
        .order_by(Product.id)
        .with_for_update(key_share=True)
    )

    in_stock = exists().where(ProductOption.product_id == Product.id, ProductOption.stock > 0)
    db.execute(
        update(Product)
        .where(Product.id.in_(product_ids), Product.status != "HIDDEN")
        .values(status=case((in_stock, "ON_SALE"), else_="SOLD_OUT"))
    )


def count_on_sale(db: Session) -> int:
    stmt = select(func.count()).select_from(Product).where(Product.status == "ON_SALE")
    return db.scalar(stmt)


def low_stock_options(
    db: Session, min_stock: int, max_stock: int, limit: int
) -> list[ProductOption]:
    stmt = (
        select(ProductOption)
        .join(Product, ProductOption.product_id == Product.id)
        .where(ProductOption.stock.between(min_stock, max_stock), Product.status != "HIDDEN")
        .options(selectinload(ProductOption.product))
        .order_by(ProductOption.stock.asc(), ProductOption.id.asc())
        .limit(limit)
    )
    return list(db.scalars(stmt))


def admin_search(
    db: Session,
    keyword: str | None,
    category_id: int | None,
    status: ProductStatus | None,
    page: PageParams,
) -> tuple[list[Product], int]:
    stmt = select(Product).options(
        selectinload(Product.category),
        selectinload(Product.options),
    )

    if keyword:
        stmt = stmt.where(
            or_(
                Product.name.icontains(keyword, autoescape=True),
                Product.brand.icontains(keyword, autoescape=True),
            )
        )

    if category_id:
        children = select(Category.id).where(Category.parent_id == category_id)
        stmt = stmt.where(
            or_(
                Product.category_id == category_id,
                Product.category_id.in_(children),
            )
        )

    if status:
        stmt = stmt.where(Product.status == status)

    return paginate(db, stmt.order_by(Product.id.desc()), page)


def count_style_tags(db: Session, ids: list[int]) -> int:
    stmt = select(func.count()).select_from(StyleTag).where(StyleTag.id.in_(ids))
    return db.scalar(stmt)


def replace_style_tags(db: Session, product_id: int, tag_ids: list[int]) -> None:
    db.execute(delete(ProductStyleTag).where(ProductStyleTag.product_id == product_id))
    db.add_all([ProductStyleTag(product_id=product_id, style_tag_id=t) for t in tag_ids])


def find_option(db: Session, product_id: int, color: str, size: str) -> ProductOption | None:
    stmt = select(ProductOption).where(
        ProductOption.product_id == product_id,
        ProductOption.color == color,
        ProductOption.size == size,
    )
    return db.scalar(stmt)


def get_measurement(db: Session, product_id: int, size: str) -> ProductMeasurement | None:
    stmt = select(ProductMeasurement).where(
        ProductMeasurement.product_id == product_id,
        ProductMeasurement.size == size,
    )
    return db.scalar(stmt)


def get_image(db: Session, product_id: int, image_id: int) -> ProductImage | None:
    stmt = select(ProductImage).where(
        ProductImage.id == image_id, ProductImage.product_id == product_id
    )
    return db.scalar(stmt)


def next_image_order(db: Session, product_id: int) -> int:
    stmt = select(func.coalesce(func.max(ProductImage.sort_order), -1) + 1).where(
        ProductImage.product_id == product_id
    )
    return db.scalar(stmt)
