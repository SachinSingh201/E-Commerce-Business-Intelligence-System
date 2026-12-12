from sqlalchemy import func
from sqlalchemy.orm import Session
from ..models.order import Order
from ..models.order_item import OrderItem
from ..models.payment import Payment
from ..models.product import Product


def _format_category(raw_name: str | None) -> str:
    if not raw_name:
        return "Uncategorized"
    return raw_name.replace("_", " ").title()


class SalesService:
    @staticmethod
    def get_monthly_sales(db: Session) -> list[dict]:
        dialect = db.bind.dialect.name if db.bind else "sqlite"
        if dialect == "postgresql":
            month_expr = func.to_char(func.date_trunc("month", Order.order_purchase_timestamp), "YYYY-MM")
        else:
            month_expr = func.strftime("%Y-%m", Order.order_purchase_timestamp)

        rows = (
            db.query(
                month_expr.label("month"),
                func.sum(Payment.payment_value).label("revenue"),
                func.count(func.distinct(Order.order_id)).label("orders"),
            )
            .join(Payment, Order.order_id == Payment.order_id)
            .filter(Order.order_purchase_timestamp.isnot(None))
            .group_by(month_expr)
            .order_by(month_expr)
            .all()
        )
        return [
            {
                "month": r.month,
                "revenue": round(float(r.revenue or 0.0), 2),
                "orders": int(r.orders or 0),
            }
            for r in rows
            if r.month
        ]

    @staticmethod
    def get_sales_by_category(db: Session, limit: int = 10) -> list[dict]:
        cat_col = func.coalesce(
            Product.product_category_name_english,
            Product.product_category_name,
            "uncategorized",
        )
        rows = (
            db.query(
                cat_col.label("category"),
                func.sum(OrderItem.price).label("revenue"),
                func.count(OrderItem.order_id).label("items_sold"),
            )
            .join(OrderItem, Product.product_id == OrderItem.product_id)
            .group_by(cat_col)
            .order_by(func.sum(OrderItem.price).desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "category": _format_category(r.category),
                "revenue": round(float(r.revenue or 0.0), 2),
                "items_sold": int(r.items_sold or 0),
            }
            for r in rows
        ]

    @staticmethod
    def get_payment_breakdown(db: Session) -> list[dict]:
        rows = (
            db.query(
                Payment.payment_type,
                func.sum(Payment.payment_value).label("total_value"),
                func.count(Payment.order_id).label("transactions"),
                func.avg(Payment.payment_installments).label("avg_installments"),
            )
            .group_by(Payment.payment_type)
            .order_by(func.sum(Payment.payment_value).desc())
            .all()
        )
        return [
            {
                "payment_type": (r.payment_type or "unknown").replace("_", " ").title(),
                "total_value": round(float(r.total_value or 0.0), 2),
                "transactions": int(r.transactions or 0),
                "avg_installments": round(float(r.avg_installments or 1.0), 1),
            }
            for r in rows
        ]
