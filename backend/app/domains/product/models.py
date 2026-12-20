from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    name: Mapped[str] = mapped_column(String(30))
    slot: Mapped[str] = mapped_column(String(10))
    sort_order: Mapped[int] = mapped_column(server_default="0")


class StyleTag(Base):
    __tablename__ = "style_tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20), unique=True)


class Product(Base, TimestampMixin):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price >= 0", name="price_nonneg"),
        Index("ix_products_category_id_status", "category_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    name: Mapped[str] = mapped_column(String(100))
    brand: Mapped[str] = mapped_column(String(50))
    gender: Mapped[str] = mapped_column(String(1), server_default="U")
    description: Mapped[str] = mapped_column(Text, server_default="")
    price: Mapped[int] = mapped_column()
    sale_price: Mapped[int | None] = mapped_column()
    status: Mapped[str] = mapped_column(String(10), server_default="ON_SALE")
    thumbnail_url: Mapped[str | None] = mapped_column(String(255))

    category: Mapped["Category"] = relationship()
    images: Mapped[list["ProductImage"]] = relationship(order_by="ProductImage.sort_order")
    options: Mapped[list["ProductOption"]] = relationship(back_populates="product")
    measurements: Mapped[list["ProductMeasurement"]] = relationship()
    # 쓰기는 ProductStyleTag 행으로만 한다.
    style_tags: Mapped[list["StyleTag"]] = relationship(
        secondary="product_style_tags", viewonly=True
    )


class ProductOption(Base):
    __tablename__ = "product_options"
    __table_args__ = (
        UniqueConstraint("product_id", "color", "size"),
        CheckConstraint("stock >= 0", name="stock_nonneg"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    color: Mapped[str] = mapped_column(String(20))
    size: Mapped[str] = mapped_column(String(10))
    stock: Mapped[int] = mapped_column(server_default="0")
    extra_price: Mapped[int] = mapped_column(server_default="0")

    product: Mapped["Product"] = relationship(back_populates="options")


class ProductMeasurement(Base):
    __tablename__ = "product_measurements"
    __table_args__ = (UniqueConstraint("product_id", "size"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    size: Mapped[str] = mapped_column(String(10))
    shoulder: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    chest: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    waist: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    length: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))


class ProductImage(Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    image_url: Mapped[str] = mapped_column(String(255))
    sort_order: Mapped[int] = mapped_column(server_default="0")


class ProductStyleTag(Base):
    __tablename__ = "product_style_tags"

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), primary_key=True
    )
    style_tag_id: Mapped[int] = mapped_column(
        ForeignKey("style_tags.id", ondelete="CASCADE"), primary_key=True, index=True
    )
