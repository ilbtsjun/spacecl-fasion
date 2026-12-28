from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, not_found
from app.core.options import PERSONAL_COLOR_COLORS
from app.core.pagination import Page, PageParams
from app.core.storage import delete_image, save_image
from app.domains.product import repository as repo
from app.domains.product.models import (
    Category,
    Product,
    ProductImage,
    ProductMeasurement,
    ProductOption,
)
from app.domains.product.schemas import (
    AdminProductItem,
    CategoryBrief,
    CategoryOut,
    MeasurementOut,
    OptionIn,
    OptionOut,
    OptionUpdate,
    ProductDetail,
    ProductImageOut,
    ProductIn,
    ProductListItem,
    ProductSearchParams,
    ProductStatus,
    StyleTagOut,
)
from app.domains.user import repository as user_repo
from app.domains.user.models import User, UserProfile


SIZE_ORDER = ["XS", "S", "M", "L", "XL", "XXL"]


def _option_out(o: ProductOption) -> OptionOut:
    return OptionOut(
        id=o.id,
        color=o.color,
        size=o.size,
        stock=o.stock,
        extra_price=o.extra_price,
        sold_out=o.stock == 0,
    )


def final_price(product: Product) -> int:
    return product.sale_price if product.sale_price is not None else product.price


def option_price(option: ProductOption) -> int:
    return final_price(option.product) + option.extra_price


def out_of_stock(option: ProductOption) -> AppError:
    return AppError(
        409,
        "OUT_OF_STOCK",
        f"{option.product.name} {option.color}/{option.size}는 {option.stock}개 남았습니다.",
    )


def genders_for(gender: str | None) -> tuple[str, ...] | None:
    if gender == "M":
        return ("M", "U")
    if gender == "F":
        return ("F", "U")
    return None


def good_colors(profile: UserProfile) -> set[str]:
    return PERSONAL_COLOR_COLORS.get(profile.personal_color, set()) | set(
        profile.preferred_colors
    )


def size_key(size: str) -> tuple:
    if size.isdigit():
        return (1, int(size))

    if size in SIZE_ORDER:
        return (0, SIZE_ORDER.index(size))

    return (2, size)


def to_list_item(
    product: Product, wished_ids: frozenset[int] = frozenset()
) -> ProductListItem:
    # TODO(찜): 찜 목록 조회 후 wished_ids 전달
    return ProductListItem(
        id=product.id,
        name=product.name,
        brand=product.brand,
        price=product.price,
        sale_price=product.sale_price,
        final_price=final_price(product),
        thumbnail_url=product.thumbnail_url,
        status=product.status,
        is_wished=product.id in wished_ids,
    )


def list_products(
    db: Session, user: User | None, params: ProductSearchParams, page: PageParams
) -> Page[ProductListItem]:
    items, total = repo.search_products(db, params, page)

    return Page(
        items=[to_list_item(p) for p in items],
        total=total,
        page=page.page,
        page_size=page.page_size,
    )


def get_detail(
    db: Session, user: User | None, product_id: int, include_hidden: bool = False
) -> ProductDetail:
    product = repo.get_product(db, product_id, include_hidden)
    if product is None:
        raise not_found("상품")

    options = sorted(product.options, key=lambda o: (o.color, size_key(o.size)))
    measurements = sorted(product.measurements, key=lambda m: size_key(m.size))
    option_items = [_option_out(o) for o in options]

    return ProductDetail(
        **to_list_item(product).model_dump(),
        gender=product.gender,
        description=product.description,
        category=CategoryBrief.model_validate(product.category),
        images=[ProductImageOut.model_validate(i) for i in product.images],
        options=option_items,
        measurements=[MeasurementOut.model_validate(m) for m in measurements],
        style_tags=[StyleTagOut.model_validate(t) for t in product.style_tags],
    )


def popular(db: Session, user: User | None, limit: int) -> list[ProductListItem]:
    items = repo.popular_products(db, limit)
    return [to_list_item(p) for p in items]


def for_you(db: Session, user: User | None, limit: int) -> list[ProductListItem]:
    profile = user_repo.get_profile(db, user.id) if user else None
    if profile is None:
        return []

    products = repo.products_for_you(
        db,
        tag_ids=[t.id for t in profile.style_tags],
        good_colors=good_colors(profile),
        avoid_colors=profile.avoid_colors,
        genders=genders_for(profile.gender),
        limit=limit,
    )
    return [to_list_item(p) for p in products]


def category_tree(db: Session) -> list[CategoryOut]:
    rows = repo.list_categories(db)
    nodes: dict[int, CategoryOut] = {}
    roots: list[CategoryOut] = []
    for row in rows:
        node = CategoryOut(id=row.id, name=row.name, slot=row.slot)
        nodes[row.id] = node
        if row.parent_id is None:
            roots.append(node)
        else:
            nodes[row.parent_id].children.append(node)
    return roots


def admin_list(
    db: Session,
    keyword: str | None,
    category_id: int | None,
    status: ProductStatus | None,
    page: PageParams,
) -> Page[AdminProductItem]:
    products, total = repo.admin_search(db, keyword, category_id, status, page)
    items = [
        AdminProductItem(
            id=p.id,
            name=p.name,
            brand=p.brand,
            category_name=p.category.name,
            price=p.price,
            sale_price=p.sale_price,
            status=p.status,
            thumbnail_url=p.thumbnail_url,
            total_stock=sum(o.stock for o in p.options),
            created_at=p.created_at,
        )
        for p in products
    ]
    return Page(items=items, total=total, page=page.page, page_size=page.page_size)


def _check_refs(db: Session, body: ProductIn) -> None:
    category = db.get(Category, body.category_id)
    if category is None or category.parent_id is None:
        raise AppError(400, "INVALID_CATEGORY", "사용할 수 없는 카테고리입니다.")
    if len(body.style_tag_ids) != repo.count_style_tags(db, body.style_tag_ids):
        raise AppError(400, "INVALID_STYLE_TAG", "사용할 수 없는 스타일 태그가 섞여 있습니다.")


def admin_create(db: Session, body: ProductIn) -> ProductDetail:
    _check_refs(db, body)
    product = Product(**body.model_dump(exclude={"style_tag_ids"}), status="SOLD_OUT")
    db.add(product)
    db.flush()
    repo.replace_style_tags(db, product.id, body.style_tag_ids)
    db.commit()
    db.expire(product)
    return get_detail(db, None, product.id, include_hidden=True)


def admin_update(db: Session, product_id: int, body: ProductIn) -> ProductDetail:
    product = repo.get_product(db, product_id, include_hidden=True)
    if product is None:
        raise not_found("상품")
    _check_refs(db, body)
    for key, value in body.model_dump(exclude={"style_tag_ids"}).items():
        setattr(product, key, value)
    repo.replace_style_tags(db, product.id, body.style_tag_ids)
    db.commit()
    db.expire(product)
    return get_detail(db, None, product.id, include_hidden=True)


def admin_hide(db: Session, product_id: int) -> None:
    product = repo.get_product(db, product_id, include_hidden=True)
    if product is None:
        raise not_found("상품")
    product.status = "HIDDEN"
    db.commit()


def admin_show(db: Session, product_id: int) -> ProductDetail:
    product = repo.get_product(db, product_id, include_hidden=True)
    if product is None:
        raise not_found("상품")
    product.status = "SOLD_OUT"
    repo.refresh_sold_out(db, [product_id])
    db.commit()
    db.expire(product)
    return get_detail(db, None, product_id, include_hidden=True)


def admin_add_option(db: Session, product_id: int, body: OptionIn) -> OptionOut:
    product = repo.get_product(db, product_id, include_hidden=True)
    if product is None:
        raise not_found("상품")
    if repo.find_option(db, product_id, body.color, body.size) is not None:
        raise AppError(409, "DUPLICATE_OPTION", "이미 같은 옵션이 있습니다.")

    option = ProductOption(
        product_id=product_id,
        color=body.color,
        size=body.size,
        stock=body.stock,
        extra_price=body.extra_price,
    )
    db.add(option)

    sizes = body.model_dump(include={"shoulder", "chest", "waist", "length"}, exclude_none=True)
    if sizes:
        measurement = repo.get_measurement(db, product_id, body.size)
        if measurement is None:
            measurement = ProductMeasurement(product_id=product_id, size=body.size)
            db.add(measurement)
        for key, value in sizes.items():
            setattr(measurement, key, value)

    repo.refresh_sold_out(db, [product_id])
    db.commit()
    return _option_out(option)


def admin_update_option(db: Session, option_id: int, body: OptionUpdate) -> OptionOut:
    options = repo.lock_options(db, [option_id])
    if not options:
        raise not_found("옵션")
    option = options[0]
    if body.expected_stock is not None and body.expected_stock != option.stock:
        raise AppError(
            409,
            "STOCK_CHANGED",
            f"그사이 재고가 {option.stock}개로 바뀌었습니다. 상품을 다시 열어 확인해 주세요.",
        )
    for key, value in body.model_dump(exclude={"expected_stock"}, exclude_none=True).items():
        setattr(option, key, value)
    repo.refresh_sold_out(db, [option.product_id])
    db.commit()
    return _option_out(option)


def admin_add_image(db: Session, product_id: int, file: UploadFile) -> ProductImageOut:
    product = repo.get_product(db, product_id, include_hidden=True)
    if product is None:
        raise not_found("상품")

    url = save_image(file, "products")
    image = ProductImage(
        product_id=product_id,
        image_url=url,
        sort_order=repo.next_image_order(db, product_id),
    )
    db.add(image)
    if product.thumbnail_url is None:
        product.thumbnail_url = url
    db.commit()
    return ProductImageOut.model_validate(image)


def admin_delete_image(db: Session, product_id: int, image_id: int) -> None:
    image = repo.get_image(db, product_id, image_id)
    if image is None:
        raise not_found("이미지")
    product = repo.get_product(db, product_id, include_hidden=True)
    if product.thumbnail_url == image.image_url:
        product.thumbnail_url = next(
            (i.image_url for i in product.images if i.id != image_id), None
        )
    db.delete(image)
    db.commit()
    delete_image(image.image_url)
