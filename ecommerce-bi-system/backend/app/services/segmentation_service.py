import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sqlalchemy import desc, func
from sqlalchemy.orm import Session
from ..models.customer import Customer
from ..models.order import Order
from ..models.payment import Payment

SEGMENT_NAMES_4 = ["Champions", "Loyal Customers", "Potential Loyalists", "At Risk"]


def _label_clusters(df: pd.DataFrame) -> dict[int, str]:
    stats = (
        df.groupby("cluster")
        .agg(recency=("recency", "mean"), frequency=("frequency", "mean"), monetary=("monetary", "mean"))
        .reset_index()
    )
    # Higher composite score = lower recency, higher frequency & monetary
    r_rank = stats["recency"].rank(ascending=False, method="dense")
    f_rank = stats["frequency"].rank(ascending=True, method="dense")
    m_rank = stats["monetary"].rank(ascending=True, method="dense")
    stats["score"] = r_rank + f_rank + m_rank
    stats = stats.sort_values("score", ascending=False).reset_index(drop=True)

    mapping = {}
    for idx, row in stats.iterrows():
        label = SEGMENT_NAMES_4[idx] if idx < len(SEGMENT_NAMES_4) else f"Segment {idx + 1}"
        mapping[int(row["cluster"])] = label
    return mapping


class SegmentationService:
    @staticmethod
    def perform_rfm_segmentation(
        db: Session, n_clusters: int = 4, sample_limit: int = 100
    ) -> dict:
        query = (
            db.query(
                Customer.customer_unique_id,
                func.max(Order.order_purchase_timestamp).label("last_purchase"),
                func.count(func.distinct(Order.order_id)).label("frequency"),
                func.sum(Payment.payment_value).label("monetary"),
            )
            .join(Order, Customer.customer_id == Order.customer_id)
            .join(Payment, Order.order_id == Payment.order_id)
            .filter(Order.order_purchase_timestamp.isnot(None))
            .group_by(Customer.customer_unique_id)
        )

        rows = query.all()
        if not rows:
            return {"summary": [], "customers": [], "total_customers": 0}

        data = pd.DataFrame(rows, columns=["customer_id", "last_purchase", "frequency", "monetary"])
        data["last_purchase"] = pd.to_datetime(data["last_purchase"])
        data["monetary"] = data["monetary"].astype(float).clip(lower=0.0)
        data["frequency"] = data["frequency"].astype(int).clip(lower=1)

        latest_date = data["last_purchase"].max()
        data["recency"] = (latest_date - data["last_purchase"]).dt.days.clip(lower=0)

        effective_clusters = max(1, min(int(n_clusters), len(data)))
        if effective_clusters == 1:
            data["cluster"] = 0
        else:
            rfm_features = data[["recency", "frequency", "monetary"]]
            rfm_log = np.log1p(rfm_features)
            scaler = StandardScaler()
            rfm_scaled = scaler.fit_transform(rfm_log)
            kmeans = KMeans(n_clusters=effective_clusters, random_state=42, n_init=10)
            data["cluster"] = kmeans.fit_predict(rfm_scaled)

        cluster_labels = _label_clusters(data)
        data["segment"] = data["cluster"].map(cluster_labels)

        total_customers = len(data)
        summary_df = (
            data.groupby(["cluster", "segment"], as_index=False)
            .agg(
                customer_count=("customer_id", "count"),
                avg_recency=("recency", "mean"),
                avg_frequency=("frequency", "mean"),
                avg_monetary=("monetary", "mean"),
                total_revenue=("monetary", "sum"),
            )
            .sort_values("avg_monetary", ascending=False)
        )
        summary = [
            {
                "cluster": int(r["cluster"]),
                "segment": r["segment"],
                "customer_count": int(r["customer_count"]),
                "share_pct": round(float(r["customer_count"]) / total_customers * 100.0, 1),
                "avg_recency": round(float(r["avg_recency"]), 1),
                "avg_frequency": round(float(r["avg_frequency"]), 2),
                "avg_monetary": round(float(r["avg_monetary"]), 2),
                "total_revenue": round(float(r["total_revenue"]), 2),
            }
            for _, r in summary_df.iterrows()
        ]

        sample_n = min(int(sample_limit), total_customers)
        sampled = data.sort_values("monetary", ascending=False).head(sample_n)
        customers = [
            {
                "customer_id": r["customer_id"],
                "recency": int(r["recency"]),
                "frequency": int(r["frequency"]),
                "monetary": round(float(r["monetary"]), 2),
                "cluster": int(r["cluster"]),
                "segment": r["segment"],
            }
            for _, r in sampled.iterrows()
        ]

        return {
            "summary": summary,
            "customers": customers,
            "total_customers": total_customers,
        }

    @staticmethod
    def get_latest_customers(db: Session, limit: int = 100) -> list[dict]:
        query = (
            db.query(
                Customer.customer_unique_id,
                Customer.customer_city,
                Customer.customer_state,
                Order.order_purchase_timestamp,
                func.sum(Payment.payment_value).label("monetary"),
            )
            .join(Order, Customer.customer_id == Order.customer_id)
            .join(Payment, Order.order_id == Payment.order_id)
            .filter(Order.order_purchase_timestamp.isnot(None))
            .group_by(
                Customer.customer_unique_id,
                Customer.customer_city,
                Customer.customer_state,
                Order.order_purchase_timestamp,
            )
            .order_by(desc(Order.order_purchase_timestamp))
            .limit(limit)
        )

        results = query.all()
        return [
            {
                "customer_id": r.customer_unique_id,
                "city": (r.customer_city or "").title(),
                "state": r.customer_state or "--",
                "order_time": r.order_purchase_timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "monetary": round(float(r.monetary or 0.0), 2),
            }
            for r in results
        ]
