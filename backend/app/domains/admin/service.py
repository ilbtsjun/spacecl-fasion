from datetime import datetime, time, timedelta

from sqlalchemy.orm import Session

from app.domains.admin.schemas import DailySales, DashboardOut, LowStockItem
from app.domains.chat import repository as chat_repo
from app.domains.order import repository as order_repo
from app.domains.order.service import KST
from app.domains.product import repository as product_repo
from app.domains.user import repository as user_repo

DAYS = 7
LOW_STOCK_MAX = 5
LOW_STOCK_LIMIT = 10


def get_dashboard(db: Session) -> DashboardOut:
    today = datetime.now(KST).date()
    start = today - timedelta(days=DAYS - 1)
    since = datetime.combine(start, time.min, tzinfo=KST)
    stats = order_repo.daily_stats(db, since)

    daily = []
    for i in range(DAYS):
        day = start + timedelta(days=i)
        orders, sales = stats.get(day, (0, 0))
        daily.append(DailySales(date=day, orders=orders, sales=sales))

    total_orders, total_sales = order_repo.order_stats(db)
    options = product_repo.low_stock_options(db, 0, 0, LOW_STOCK_LIMIT)
    options += product_repo.low_stock_options(db, 1, LOW_STOCK_MAX, LOW_STOCK_LIMIT)
    low_stock = [
        LowStockItem(
            product_id=o.product_id,
            product_name=o.product.name,
            color=o.color,
            size=o.size,
            stock=o.stock,
        )
        for o in options
    ]

    return DashboardOut(
        total_orders=total_orders,
        total_sales=total_sales,
        today_orders=daily[-1].orders,
        today_sales=daily[-1].sales,
        user_count=user_repo.count_users(db),
        on_sale_count=product_repo.count_on_sale(db),
        daily_sales=daily,
        low_stock=low_stock,
        chat_fail_rate=chat_repo.fail_rate(db, since),
    )
