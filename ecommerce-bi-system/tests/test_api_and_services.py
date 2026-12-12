import importlib.util
import json
from pathlib import Path
import sys
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

BI_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = BI_DIR / "backend"
FRONTEND_APP_PATH = BI_DIR / "frontend" / "app.py"
REPO_ROOT = BI_DIR.parent

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import build_engine, get_db  # noqa: E402
from app.etl import run_etl  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402

_spec = importlib.util.spec_from_file_location("flask_frontend_app", FRONTEND_APP_PATH)
flask_frontend_module = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(flask_frontend_module)


def _write_sample_olist_csvs(raw_dir: Path) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [
            {"customer_id": "c1", "customer_unique_id": "u1", "customer_zip_code_prefix": 1001, "customer_city": "sao paulo", "customer_state": "SP"},
            {"customer_id": "c2", "customer_unique_id": "u1", "customer_zip_code_prefix": 1001, "customer_city": "sao paulo", "customer_state": "SP"},
            {"customer_id": "c3", "customer_unique_id": "u2", "customer_zip_code_prefix": 2001, "customer_city": "rio de janeiro", "customer_state": "RJ"},
            {"customer_id": "c4", "customer_unique_id": "u3", "customer_zip_code_prefix": 3001, "customer_city": "belo horizonte", "customer_state": "MG"},
            {"customer_id": "c5", "customer_unique_id": "u4", "customer_zip_code_prefix": 4001, "customer_city": "curitiba", "customer_state": "PR"},
        ]
    ).to_csv(raw_dir / "olist_customers_dataset.csv", index=False)

    pd.DataFrame(
        [
            {"seller_id": "s1", "seller_zip_code_prefix": 1001, "seller_city": "sao paulo", "seller_state": "SP"},
            {"seller_id": "s2", "seller_zip_code_prefix": 2001, "seller_city": "rio de janeiro", "seller_state": "RJ"},
        ]
    ).to_csv(raw_dir / "olist_sellers_dataset.csv", index=False)

    pd.DataFrame(
        [
            {"product_id": "p1", "product_category_name": "beleza_saude", "product_name_lenght": 20, "product_description_lenght": 100, "product_photos_qty": 2, "product_weight_g": 200, "product_length_cm": 10, "product_height_cm": 10, "product_width_cm": 10},
            {"product_id": "p2", "product_category_name": "eletronicos", "product_name_lenght": 15, "product_description_lenght": 80, "product_photos_qty": 1, "product_weight_g": 500, "product_length_cm": 15, "product_height_cm": 12, "product_width_cm": 8},
        ]
    ).to_csv(raw_dir / "olist_products_dataset.csv", index=False)

    pd.DataFrame(
        [
            {"product_category_name": "beleza_saude", "product_category_name_english": "health_beauty"},
            {"product_category_name": "eletronicos", "product_category_name_english": "electronics"},
        ]
    ).to_csv(raw_dir / "product_category_name_translation.csv", index=False)

    pd.DataFrame(
        [
            {"order_id": "o1", "customer_id": "c1", "order_status": "delivered", "order_purchase_timestamp": "2018-01-05 10:00:00", "order_approved_at": "2018-01-05 10:15:00", "order_delivered_carrier_date": "2018-01-06 10:00:00", "order_delivered_customer_date": "2018-01-10 10:00:00", "order_estimated_delivery_date": "2018-01-15 00:00:00"},
            {"order_id": "o2", "customer_id": "c2", "order_status": "delivered", "order_purchase_timestamp": "2018-02-10 11:00:00", "order_approved_at": "2018-02-10 11:15:00", "order_delivered_carrier_date": "2018-02-11 11:00:00", "order_delivered_customer_date": "2018-02-14 11:00:00", "order_estimated_delivery_date": "2018-02-16 00:00:00"},
            {"order_id": "o3", "customer_id": "c3", "order_status": "delivered", "order_purchase_timestamp": "2018-03-12 12:00:00", "order_approved_at": "2018-03-12 12:15:00", "order_delivered_carrier_date": "2018-03-13 12:00:00", "order_delivered_customer_date": "2018-03-25 12:00:00", "order_estimated_delivery_date": "2018-03-18 00:00:00"},
            {"order_id": "o4", "customer_id": "c4", "order_status": "delivered", "order_purchase_timestamp": "2018-03-20 14:00:00", "order_approved_at": "2018-03-20 14:15:00", "order_delivered_carrier_date": "2018-03-21 14:00:00", "order_delivered_customer_date": "2018-03-23 14:00:00", "order_estimated_delivery_date": "2018-03-24 00:00:00"},
            {"order_id": "o5", "customer_id": "c5", "order_status": "delivered", "order_purchase_timestamp": "2018-04-02 09:00:00", "order_approved_at": "2018-04-02 09:15:00", "order_delivered_carrier_date": "2018-04-03 09:00:00", "order_delivered_customer_date": "2018-04-05 09:00:00", "order_estimated_delivery_date": "2018-04-08 00:00:00"},
        ]
    ).to_csv(raw_dir / "olist_orders_dataset.csv", index=False)

    pd.DataFrame(
        [
            {"order_id": "o1", "order_item_id": 1, "product_id": "p1", "seller_id": "s1", "shipping_limit_date": "2018-01-08 00:00:00", "price": 100.0, "freight_value": 15.0},
            {"order_id": "o2", "order_item_id": 1, "product_id": "p2", "seller_id": "s1", "shipping_limit_date": "2018-02-13 00:00:00", "price": 250.0, "freight_value": 20.0},
            {"order_id": "o3", "order_item_id": 1, "product_id": "p2", "seller_id": "s2", "shipping_limit_date": "2018-03-15 00:00:00", "price": 180.0, "freight_value": 25.0},
            {"order_id": "o4", "order_item_id": 1, "product_id": "p1", "seller_id": "s1", "shipping_limit_date": "2018-03-22 00:00:00", "price": 90.0, "freight_value": 12.0},
            {"order_id": "o5", "order_item_id": 1, "product_id": "p1", "seller_id": "s2", "shipping_limit_date": "2018-04-04 00:00:00", "price": 120.0, "freight_value": 18.0},
        ]
    ).to_csv(raw_dir / "olist_order_items_dataset.csv", index=False)

    pd.DataFrame(
        [
            {"order_id": "o1", "payment_sequential": 1, "payment_type": "credit_card", "payment_installments": 3, "payment_value": 115.0},
            {"order_id": "o2", "payment_sequential": 1, "payment_type": "credit_card", "payment_installments": 5, "payment_value": 270.0},
            {"order_id": "o3", "payment_sequential": 1, "payment_type": "boleto", "payment_installments": 1, "payment_value": 205.0},
            {"order_id": "o4", "payment_sequential": 1, "payment_type": "voucher", "payment_installments": 1, "payment_value": 102.0},
            {"order_id": "o5", "payment_sequential": 1, "payment_type": "debit_card", "payment_installments": 1, "payment_value": 138.0},
        ]
    ).to_csv(raw_dir / "olist_order_payments_dataset.csv", index=False)

    pd.DataFrame(
        [
            {"review_id": "r1", "order_id": "o1", "review_score": 5, "review_comment_title": None, "review_comment_message": None, "review_creation_date": "2018-01-11 00:00:00", "review_answer_timestamp": "2018-01-11 12:00:00"},
            {"review_id": "r2", "order_id": "o2", "review_score": 5, "review_comment_title": None, "review_comment_message": None, "review_creation_date": "2018-02-15 00:00:00", "review_answer_timestamp": "2018-02-15 12:00:00"},
            {"review_id": "r3", "order_id": "o3", "review_score": 1, "review_comment_title": None, "review_comment_message": None, "review_creation_date": "2018-03-26 00:00:00", "review_answer_timestamp": "2018-03-26 12:00:00"},
            {"review_id": "r4", "order_id": "o4", "review_score": 4, "review_comment_title": None, "review_comment_message": None, "review_creation_date": "2018-03-24 00:00:00", "review_answer_timestamp": "2018-03-24 12:00:00"},
            {"review_id": "r5", "order_id": "o5", "review_score": 5, "review_comment_title": None, "review_comment_message": None, "review_creation_date": "2018-04-06 00:00:00", "review_answer_timestamp": "2018-04-06 12:00:00"},
        ]
    ).to_csv(raw_dir / "olist_order_reviews_dataset.csv", index=False)

    pd.DataFrame(
        [
            {"geolocation_zip_code_prefix": 1001, "geolocation_lat": -23.55, "geolocation_lng": -46.63, "geolocation_city": "sao paulo", "geolocation_state": "SP"},
            {"geolocation_zip_code_prefix": 2001, "geolocation_lat": -22.90, "geolocation_lng": -43.17, "geolocation_city": "rio de janeiro", "geolocation_state": "RJ"},
            {"geolocation_zip_code_prefix": 3001, "geolocation_lat": -19.91, "geolocation_lng": -43.93, "geolocation_city": "belo horizonte", "geolocation_state": "MG"},
            {"geolocation_zip_code_prefix": 4001, "geolocation_lat": -25.42, "geolocation_lng": -49.27, "geolocation_city": "curitiba", "geolocation_state": "PR"},
        ]
    ).to_csv(raw_dir / "olist_geolocation_dataset.csv", index=False)


@pytest.fixture()
def client(tmp_path):
    raw_dir = tmp_path / "raw"
    _write_sample_olist_csvs(raw_dir)
    db_url = f"sqlite:///{(tmp_path / 'test_olist.db').as_posix()}"

    counts = run_etl(raw_dir=raw_dir, database_url=db_url)
    assert counts["orders"] == 5
    assert counts["sellers"] == 2
    assert counts["order_reviews"] == 5

    eng = build_engine(db_url)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=eng)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    fastapi_app.dependency_overrides[get_db] = override_get_db
    with TestClient(fastapi_app) as test_client:
        yield test_client
    fastapi_app.dependency_overrides.clear()


def test_health_and_kpis(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["orders"] == 5

    summary = client.get("/api/dashboard/summary")
    assert summary.status_code == 200
    data = summary.json()
    assert data["total_revenue"] == 830.0
    assert data["total_orders"] == 5
    assert data["total_customers"] == 4  # u1 placed 2 orders
    assert data["total_sellers"] == 2
    assert data["on_time_delivery_rate"] == 80.0
    assert data["repeat_customer_rate"] == 25.0
    assert data["avg_review_score"] == 4.0


def test_sales_and_operations_endpoints(client):
    monthly = client.get("/api/sales/monthly").json()
    assert [m["month"] for m in monthly] == ["2018-01", "2018-02", "2018-03", "2018-04"]

    categories = client.get("/api/sales/category").json()
    cat_names = {c["category"] for c in categories}
    assert "Electronics" in cat_names
    assert "Health Beauty" in cat_names

    payments = client.get("/api/sales/payments").json()
    assert len(payments) == 4

    sellers = client.get("/api/operations/sellers").json()
    assert len(sellers) == 2
    assert sellers[0]["seller_id"] == "s1"

    geo = client.get("/api/operations/geo").json()
    assert len(geo) == 4
    assert any(g["state"] == "SP" for g in geo)

    sla = client.get("/api/operations/delivery-sla").json()
    assert len(sla) >= 2
    severely_late = [b for b in sla if "Severely Late" in b["bucket"]]
    assert severely_late[0]["avg_review_score"] == 1.0


def test_rfm_segmentation_handles_small_sample_and_labels(client):
    res = client.get("/api/customers/segmentation?clusters=4&limit=100")
    assert res.status_code == 200
    payload = res.json()
    assert payload["total_customers"] == 4
    assert len(payload["customers"]) == 4
    assert all("segment" in c for c in payload["customers"])
    assert len(payload["summary"]) == 4

    latest = client.get("/api/customers/latest?limit=10").json()
    assert len(latest) == 5


def test_forecast_and_csv_upload_upserts_foreign_keys(client):
    forecast = client.get("/api/forecast/?periods=14")
    assert forecast.status_code == 200
    f_data = forecast.json()
    assert len(f_data) >= 14
    assert any(item["is_forecast"] for item in f_data)

    # Reject non-CSV
    bad = client.post("/api/sales/upload", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert bad.status_code == 400

    # Upload brand-new customer_id, product_id, seller_id (must auto-upsert without FK crash!)
    csv_bytes = (
        "order_id,customer_id,product_id,seller_id,price,payment_value,customer_state,product_category_name_english\n"
        "new_ord_101,new_cust_101,new_prod_101,new_seller_101,300.0,320.0,SP,computers_accessories\n"
    ).encode("utf-8")
    upload = client.post("/api/sales/upload", files={"file": ("orders.csv", csv_bytes, "text/csv")})
    assert upload.status_code == 200
    u_json = upload.json()
    assert u_json["success"] == 1
    assert u_json["failed"] == 0

    updated_kpis = client.get("/api/dashboard/summary").json()
    assert updated_kpis["total_orders"] == 6
    assert updated_kpis["total_revenue"] == 1150.0


def test_flask_frontend_routes():
    flask_client = flask_frontend_module.app.test_client()
    for route in ("/", "/operations", "/customers", "/forecast", "/upload", "/health"):
        resp = flask_client.get(route)
        assert resp.status_code == 200, f"Flask route {route} failed"


def test_github_pages_snapshot_is_valid():
    snapshot_path = REPO_ROOT / "docs" / "data" / "olist_snapshot.json"
    assert snapshot_path.exists()
    data = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert data["kpis"]["total_orders"] == 99441
    assert len(data["geo"]) >= 20
    assert len(data["sellers"]) == 15
    assert len(data["forecast_30"]) >= 30
