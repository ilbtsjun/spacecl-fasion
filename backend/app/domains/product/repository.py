from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.pagination import PageParams, paginate
from app.domains.product.models import (
    Category,
    Product,
    ProductOption,
    ProductStyleTag,
    StyleTag,
)
from app.domains.product.schemas import ProductSearchParams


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
        name = Product.name.ilike(f"%{params.keyword}%")
        brand = Product.brand.ilike(f"%{params.keyword}%")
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
    else:
        # new, popular. TODO(6단계): popular는 판매량 서브쿼리 outerjoin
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
    # TODO(6단계): 판매량 순으로 교체. 주문 데이터가 생기기 전까지는 최신순
    stmt = select(Product).where(Product.status == "ON_SALE").order_by(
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
