import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import REPO_ROOT
from app.core.database import SessionLocal
from app.services.forecast_service import ForecastService
from app.services.kpi_service import KPIService
from app.services.operations_service import OperationsService
from app.services.sales_service import SalesService
from app.services.segmentation_service import SegmentationService


def export_snapshot(output_path: Path | None = None) -> Path:
    target = output_path or (REPO_ROOT / "docs" / "data" / "olist_snapshot.json")
    target.parent.mkdir(parents=True, exist_ok=True)

    db = SessionLocal()
    try:
        snapshot = {
            "meta": {
                "company": "Olist Brazil Marketplace",
                "dataset": "Olist Brazilian E-Commerce Public Dataset (9 relational CSVs)",
                "source": "Precomputed real-data snapshot (connect Oracle Cloud API for live DB + WebSocket mode)",
            },
            "kpis": KPIService.get_kpi_summary(db),
            "monthly_sales": SalesService.get_monthly_sales(db),
            "categories": SalesService.get_sales_by_category(db, limit=10),
            "payments": SalesService.get_payment_breakdown(db),
            "sellers": OperationsService.get_top_sellers(db, limit=15),
            "geo": OperationsService.get_geo_performance(db),
            "delivery_sla": OperationsService.get_delivery_sla_impact(db),
            "segmentation": SegmentationService.perform_rfm_segmentation(db, n_clusters=4, sample_limit=100),
            "latest_customers": SegmentationService.get_latest_customers(db, limit=50),
            "forecast_30": ForecastService.forecast_sales(db, periods=30),
            "forecast_90": ForecastService.forecast_sales(db, periods=90),
        }
    finally:
        db.close()

    target.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(f"Exported Olist snapshot to {target} ({target.stat().st_size / 1024:.1f} KB)")
    return target


if __name__ == "__main__":
    export_snapshot()
