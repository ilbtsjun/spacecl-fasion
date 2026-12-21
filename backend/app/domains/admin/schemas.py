from datetime import date

from app.core.schemas import CamelModel


class DailySales(CamelModel):
    date: date
    orders: int
    sales: int


class LowStockItem(CamelModel):
    product_id: int
    product_name: str
    color: str
    size: str
    stock: int


class DashboardOut(CamelModel):
    total_orders: int
    total_sales: int
    today_orders: int
    today_sales: int
    user_count: int
    on_sale_count: int
    daily_sales: list[DailySales]
    low_stock: list[LowStockItem]
    chat_fail_rate: float | None
