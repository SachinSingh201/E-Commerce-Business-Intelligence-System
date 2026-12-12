from sqlalchemy import func, case
from sqlalchemy.orm import Session
from ..models.customer import Customer
from ..models.order import Order
from ..models.payment import Payment
from ..models.review import OrderReview
from ..models.seller import Seller


class KPIService:
    @staticmethod
    def get_total_revenue(db: Session) -> float:
        val = db.query(func.sum(Payment.payment_value)).scalar()
        return round(float(val or 0.0), 2)

    @staticmethod
    def get_total_orders(db: Session) -> int:
        return int(db.query(func.count(Order.order_id)).scalar() or 0)

    @staticmethod
    def get_total_customers(db: Session) -> int:
        # Distinct customer_unique_id represents actual unique shoppers in Olist
        unique_cnt = db.query(func.count(func.distinct(Customer.customer_unique_id))).scalar()
        if unique_cnt:
            return int(unique_cnt)
        return int(db.query(func.count(Customer.customer_id)).scalar() or 0)

    @staticmethod
    def get_total_sellers(db: Session) -> int:
        return int(db.query(func.count(Seller.seller_id)).scalar() or 0)

    @staticmethod
    def get_avg_order_value(db: Session) -> float:
        revenue = KPIService.get_total_revenue(db)
        orders = KPIService.get_total_orders(db)
        return round(revenue / orders, 2) if orders > 0 else 0.0

    @staticmethod
    def get_avg_review_score(db: Session) -> float:
        val = db.query(func.avg(OrderReview.review_score)).scalar()
        return round(float(val or 0.0), 2)

    @staticmethod
    def get_on_time_delivery_rate(db: Session) -> float:
        row = (
            db.query(
                func.count(Order.order_id).label("delivered"),
                func.sum(
                    case(
                        (Order.order_delivered_customer_date <= Order.order_estimated_delivery_date, 1),
                        else_=0,
                    )
                ).label("on_time"),
            )
            .filter(
                Order.order_delivered_customer_date.isnot(None),
                Order.order_estimated_delivery_date.isnot(None),
            )
            .first()
        )
        if not row or not row.delivered:
            return 0.0
        return round((float(row.on_time or 0) / float(row.delivered)) * 100.0, 2)

    @staticmethod
    def get_repeat_customer_rate(db: Session) -> float:
        subq = (
            db.query(
                Customer.customer_unique_id,
                func.count(Order.order_id).label("order_cnt"),
            )
            .join(Order, Customer.customer_id == Order.customer_id)
            .group_by(Customer.customer_unique_id)
            .subquery()
        )
        total_buyers = db.query(func.count(subq.c.customer_unique_id)).scalar() or 0
        if total_buyers == 0:
            return 0.0
        repeat_buyers = (
            db.query(func.count(subq.c.customer_unique_id))
            .filter(subq.c.order_cnt > 1)
            .scalar()
            or 0
        )
        return round((float(repeat_buyers) / float(total_buyers)) * 100.0, 2)

    @staticmethod
    def get_kpi_summary(db: Session) -> dict:
        total_revenue = KPIService.get_total_revenue(db)
        total_orders = KPIService.get_total_orders(db)
        return {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "total_customers": KPIService.get_total_customers(db),
            "total_sellers": KPIService.get_total_sellers(db),
            "avg_order_value": round(total_revenue / total_orders, 2) if total_orders > 0 else 0.0,
            "avg_review_score": KPIService.get_avg_review_score(db),
            "on_time_delivery_rate": KPIService.get_on_time_delivery_rate(db),
            "repeat_customer_rate": KPIService.get_repeat_customer_rate(db),
        }
