from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin
from app.domains.product.models import Product


class Outfit(Base, TimestampMixin):
    __tablename__ = "outfits"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(50))
    occasion: Mapped[str] = mapped_column(String(10))
    budget: Mapped[int] = mapped_column()
    # 저장 시점의 판매가 합계. 서버가 다시 계산한 값이다.
    total_price: Mapped[int] = mapped_column()

    items: Mapped[list["OutfitItem"]] = relationship(cascade="all, delete-orphan")


class OutfitItem(Base):
    __tablename__ = "outfit_items"
    __table_args__ = (UniqueConstraint("outfit_id", "slot"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    outfit_id: Mapped[int] = mapped_column(
        ForeignKey("outfits.id", ondelete="CASCADE"), index=True
    )
    slot: Mapped[str] = mapped_column(String(10))
    # 상품은 지우지 않고 HIDDEN으로 숨기므로 ondelete를 두지 않는다.
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))

    product: Mapped[Product] = relationship()
