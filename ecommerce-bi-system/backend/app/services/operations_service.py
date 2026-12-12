import pandas as pd
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..models.customer import Customer
from ..models.geolocation import GeolocationCentroid
from ..models.order import Order
from ..models.order_item import OrderItem
from ..models.payment import Payment
from ..models.review import OrderReview
from ..models.seller import Seller

BRAZIL_STATE_NAMES = {
    "AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapa",
    "BA": "Bahia", "CE": "Ceara", "DF": "Distrito Federal", "ES": "Espirito Santo",
    "GO": "Goias", "MA": "Maranhao", "MG": "Minas Gerais", "MS": "Mato Grosso do Sul",
    "MT": "Mato Grosso", "PA": "Para", "PB": "Paraiba", "PE": "Pernambuco",
    "PI": "Piaui", "PR": "Parana", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RO": "Rondonia", "RR": "Roraima", "RS": "Rio Grande do Sul", "SC": "Santa Catarina",
    "SE": "Sergipe", "SP": "Sao Paulo", "TO": "Tocantins",
}


class OperationsService:
    @staticmethod
    def get_top_sellers(db: Session, limit: int = 15) -> list[dict]:
        rows = (
            db.query(
                Seller.seller_id,
                Seller.seller_city,
                Seller.seller_state,
                OrderItem.order_id,
                OrderItem.price,
                OrderItem.freight_value,
                Order.order_delivered_customer_date,
                Order.order_estimated_delivery_date,
                OrderReview.review_score,
            )
            .join(OrderItem, Seller.seller_id == OrderItem.seller_id)
            .join(Order, OrderItem.order_id == Order.order_id)
            .outerjoin(OrderReview, Order.order_id == OrderReview.order_id)
            .all()
        )
        if not rows:
            return []

        df = pd.DataFrame(
            rows,
            columns=[
                "seller_id",
                "seller_city",
                "seller_state",
                "order_id",
                "price",
                "freight_value",
                "delivered_at",
                "estimated_at",
                "review_score",
            ],
        )
        df["delivered_at"] = pd.to_datetime(df["delivered_at"], errors="coerce")
        df["estimated_at"] = pd.to_datetime(df["estimated_at"], errors="coerce")
        df["is_on_time"] = df["delivered_at"] <= df["estimated_at"]

        grouped = (
            df.groupby(["seller_id", "seller_city", "seller_state"], dropna=False)
            .agg(
                orders=("order_id", "nunique"),
                items_sold=("order_id", "count"),
                gmv=("price", "sum"),
                freight_total=("freight_value", "sum"),
                avg_review=("review_score", "mean"),
                delivered_cnt=("delivered_at", lambda s: s.notna().sum()),
                on_time_cnt=("is_on_time", "sum"),
            )
            .reset_index()
            .sort_values("gmv", ascending=False)
            .head(limit)
        )

        results = []
        for _, r in grouped.iterrows():
            delivered_cnt = int(r["delivered_cnt"] or 0)
            on_time_rate = (float(r["on_time_cnt"]) / delivered_cnt * 100.0) if delivered_cnt > 0 else 0.0
            gmv = float(r["gmv"] or 0.0)
            freight = float(r["freight_total"] or 0.0)
            results.append(
                {
                    "seller_id": r["seller_id"],
                    "seller_city": (r["seller_city"] or "Unknown").title(),
                    "seller_state": r["seller_state"] or "--",
                    "orders": int(r["orders"]),
                    "items_sold": int(r["items_sold"]),
                    "gmv": round(gmv, 2),
                    "freight_ratio": round((freight / gmv) * 100.0, 1) if gmv > 0 else 0.0,
                    "avg_review_score": round(float(r["avg_review"]), 2) if pd.notna(r["avg_review"]) else None,
                    "on_time_rate": round(on_time_rate, 1),
                }
            )
        return results

    @staticmethod
    def get_geo_performance(db: Session) -> list[dict]:
        rows = (
            db.query(
                Customer.customer_state,
                Order.order_id,
                Order.order_purchase_timestamp,
                Order.order_delivered_customer_date,
                Order.order_estimated_delivery_date,
                Payment.payment_value,
            )
            .join(Order, Customer.customer_id == Order.customer_id)
            .join(Payment, Order.order_id == Payment.order_id)
            .all()
        )
        if not rows:
            return []

        df = pd.DataFrame(
            rows,
            columns=[
                "state",
                "order_id",
                "purchased_at",
                "delivered_at",
                "estimated_at",
                "payment_value",
            ],
        )
        df["purchased_at"] = pd.to_datetime(df["purchased_at"], errors="coerce")
        df["delivered_at"] = pd.to_datetime(df["delivered_at"], errors="coerce")
        df["estimated_at"] = pd.to_datetime(df["estimated_at"], errors="coerce")
        df["delivery_days"] = (df["delivered_at"] - df["purchased_at"]).dt.total_seconds() / 86400.0
        df["is_late"] = df["delivered_at"] > df["estimated_at"]

        # Aggregate geolocation centroids per state
        geo_rows = (
            db.query(
                GeolocationCentroid.state,
                func.avg(GeolocationCentroid.lat).label("lat"),
                func.avg(GeolocationCentroid.lng).label("lng"),
            )
            .group_by(GeolocationCentroid.state)
            .all()
        )
        geo_map = {g.state: (float(g.lat), float(g.lng)) for g in geo_rows if g.state}

        grouped = (
            df.groupby("state", dropna=True)
            .agg(
                orders=("order_id", "nunique"),
                revenue=("payment_value", "sum"),
                avg_delivery_days=("delivery_days", "mean"),
                delivered_cnt=("delivered_at", lambda s: s.notna().sum()),
                late_cnt=("is_late", "sum"),
            )
            .reset_index()
            .sort_values("revenue", ascending=False)
        )

        results = []
        for _, r in grouped.iterrows():
            st = r["state"]
            orders_cnt = int(r["orders"])
            rev = float(r["revenue"] or 0.0)
            delivered_cnt = int(r["delivered_cnt"] or 0)
            late_rate = (float(r["late_cnt"]) / delivered_cnt * 100.0) if delivered_cnt > 0 else 0.0
            lat, lng = geo_map.get(st, (-14.235, -51.925))
            results.append(
                {
                    "state": st,
                    "state_name": BRAZIL_STATE_NAMES.get(st, st),
                    "lat": round(lat, 4),
                    "lng": round(lng, 4),
                    "orders": orders_cnt,
                    "revenue": round(rev, 2),
                    "avg_order_value": round(rev / orders_cnt, 2) if orders_cnt > 0 else 0.0,
                    "avg_delivery_days": round(float(r["avg_delivery_days"]), 1)
                    if pd.notna(r["avg_delivery_days"])
                    else None,
                    "late_rate": round(late_rate, 1),
                }
            )
        return results

    @staticmethod
    def get_delivery_sla_impact(db: Session) -> list[dict]:
        rows = (
            db.query(
                Order.order_delivered_customer_date,
                Order.order_estimated_delivery_date,
                OrderReview.review_score,
            )
            .join(OrderReview, Order.order_id == OrderReview.order_id)
            .filter(
                Order.order_delivered_customer_date.isnot(None),
                Order.order_estimated_delivery_date.isnot(None),
                OrderReview.review_score.isnot(None),
            )
            .all()
        )
        if not rows:
            return []

        df = pd.DataFrame(rows, columns=["delivered_at", "estimated_at", "review_score"])
        df["delivered_at"] = pd.to_datetime(df["delivered_at"])
        df["estimated_at"] = pd.to_datetime(df["estimated_at"])
        df["delay_days"] = (df["delivered_at"] - df["estimated_at"]).dt.total_seconds() / 86400.0

        def _bucket(d: float) -> str:
            if d <= -3:
                return "Early (>3d early)"
            if d <= 0:
                return "On Time (0-3d early)"
            if d <= 5:
                return "Slightly Late (1-5d)"
            return "Severely Late (>5d)"

        order_seq = [
            "Early (>3d early)",
            "On Time (0-3d early)",
            "Slightly Late (1-5d)",
            "Severely Late (>5d)",
        ]
        df["sla_bucket"] = df["delay_days"].apply(_bucket)
        grouped = (
            df.groupby("sla_bucket")
            .agg(orders=("review_score", "count"), avg_review=("review_score", "mean"))
            .reindex(order_seq)
            .dropna(subset=["orders"])
            .reset_index()
        )
        total = float(grouped["orders"].sum()) or 1.0
        return [
            {
                "bucket": r["sla_bucket"],
                "orders": int(r["orders"]),
                "share_pct": round(float(r["orders"]) / total * 100.0, 1),
                "avg_review_score": round(float(r["avg_review"]), 2),
            }
            for _, r in grouped.iterrows()
        ]
