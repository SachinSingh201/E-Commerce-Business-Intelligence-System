import time
import numpy as np
import pandas as pd
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..core.config import settings
from ..models.order import Order
from ..models.payment import Payment

try:
    from prophet import Prophet
except Exception:  # pragma: no cover - fallback when Prophet/CmdStan unavailable
    Prophet = None


class ForecastService:
    _cache: dict[tuple[int, str, int], tuple[float, list[dict]]] = {}

    @classmethod
    def invalidate_cache(cls) -> None:
        cls._cache.clear()

    @staticmethod
    def _fallback_forecast(df: pd.DataFrame, periods: int) -> list[dict]:
        df = df.sort_values("ds").reset_index(drop=True)
        n = len(df)
        x = np.arange(n, dtype=float)
        y = df["y"].astype(float).values
        slope, intercept = np.polyfit(x, y, 1) if n >= 2 else (0.0, float(y[0]))
        std = float(np.std(y)) if n >= 2 else float(y[0]) * 0.15

        last_date = df["ds"].max()
        rows = []
        # Include recent history + future forecast horizon
        history_tail = df.tail(30)
        for idx, row in history_tail.iterrows():
            yhat = max(0.0, float(intercept + slope * idx))
            rows.append(
                {
                    "ds": row["ds"].strftime("%Y-%m-%d"),
                    "actual": round(float(row["y"]), 2),
                    "yhat": round(yhat, 2),
                    "yhat_lower": round(max(0.0, yhat - 1.28 * std), 2),
                    "yhat_upper": round(yhat + 1.28 * std, 2),
                    "is_forecast": False,
                }
            )
        for step in range(1, periods + 1):
            future_date = last_date + pd.Timedelta(days=step)
            yhat = max(0.0, float(intercept + slope * (n - 1 + step)))
            rows.append(
                {
                    "ds": future_date.strftime("%Y-%m-%d"),
                    "actual": None,
                    "yhat": round(yhat, 2),
                    "yhat_lower": round(max(0.0, yhat - 1.28 * std), 2),
                    "yhat_upper": round(yhat + 1.28 * std, 2),
                    "is_forecast": True,
                }
            )
        return rows

    @classmethod
    def forecast_sales(cls, db: Session, periods: int = 30, refresh: bool = False) -> list[dict]:
        periods = max(7, min(int(periods), 180))

        sales_data = (
            db.query(
                func.date(Order.order_purchase_timestamp).label("ds"),
                func.sum(Payment.payment_value).label("y"),
            )
            .join(Payment, Order.order_id == Payment.order_id)
            .filter(Order.order_purchase_timestamp.isnot(None))
            .group_by(func.date(Order.order_purchase_timestamp))
            .order_by(func.date(Order.order_purchase_timestamp))
            .all()
        )
        if not sales_data:
            return []

        df = pd.DataFrame(sales_data, columns=["ds", "y"])
        df["ds"] = pd.to_datetime(df["ds"])
        df["y"] = df["y"].astype(float)

        cache_key = (periods, df["ds"].max().strftime("%Y-%m-%d"), len(df))
        now = time.monotonic()
        if not refresh and cache_key in cls._cache:
            cached_at, cached_result = cls._cache[cache_key]
            if (now - cached_at) < settings.FORECAST_CACHE_TTL_SECONDS:
                return cached_result

        if Prophet is None or len(df) < 14:
            records = cls._fallback_forecast(df, periods)
            cls._cache[cache_key] = (now, records)
            return records

        try:
            model = Prophet(daily_seasonality=False, weekly_seasonality=True, yearly_seasonality=len(df) >= 365)
            model.fit(df[["ds", "y"]])
            future = model.make_future_dataframe(periods=periods)
            forecast = model.predict(future)

            last_hist_date = df["ds"].max()
            merged = forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].merge(
                df[["ds", "y"]], on="ds", how="left"
            )
            tail = merged.tail(periods + 30)
            records = [
                {
                    "ds": r["ds"].strftime("%Y-%m-%d"),
                    "actual": round(float(r["y"]), 2) if pd.notna(r["y"]) else None,
                    "yhat": round(max(0.0, float(r["yhat"])), 2),
                    "yhat_lower": round(max(0.0, float(r["yhat_lower"])), 2),
                    "yhat_upper": round(max(0.0, float(r["yhat_upper"])), 2),
                    "is_forecast": bool(r["ds"] > last_hist_date),
                }
                for _, r in tail.iterrows()
            ]
        except Exception:
            records = cls._fallback_forecast(df, periods)

        cls._cache[cache_key] = (now, records)
        return records
