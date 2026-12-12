from pathlib import Path
import sys
import pandas as pd
from sqlalchemy import text

# Ensure ecommerce-bi-system/backend is importable regardless of cwd
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import DATA_RAW_DIR, settings
from app.core.database import Base, build_engine
from app.models import (  # noqa: F401 - registers all SQLAlchemy models
    Customer,
    GeolocationCentroid,
    Order,
    OrderItem,
    OrderReview,
    Payment,
    Product,
    Seller,
)


def _clear_tables(conn, dialect_name: str) -> None:
    tables = [
        "order_reviews",
        "payments",
        "order_items",
        "orders",
        "products",
        "sellers",
        "customers",
        "geolocation_centroids",
    ]
    if dialect_name == "postgresql":
        conn.execute(text(f"TRUNCATE TABLE {', '.join(tables)} CASCADE"))
    else:
        for table in tables:
            conn.execute(text(f"DELETE FROM {table}"))


def _write_df(df: pd.DataFrame, table_name: str, engine, dialect_name: str) -> None:
    if df.empty:
        return
    if dialect_name == "postgresql":
        df.to_sql(table_name, engine, if_exists="append", index=False, chunksize=2000, method="multi")
    else:
        df.to_sql(table_name, engine, if_exists="append", index=False, chunksize=1000)


def run_etl(raw_dir: Path | str | None = None, database_url: str | None = None) -> dict:
    raw_path = Path(raw_dir) if raw_dir else DATA_RAW_DIR
    eng = build_engine(database_url or settings.DATABASE_URL)
    dialect_name = eng.dialect.name

    print(f"Starting Olist 9-table ETL into {dialect_name} ({raw_path})...")

    # 1. Load core relational CSVs
    customers = pd.read_csv(raw_path / "olist_customers_dataset.csv")
    sellers = pd.read_csv(raw_path / "olist_sellers_dataset.csv")
    products = pd.read_csv(raw_path / "olist_products_dataset.csv")
    translation = pd.read_csv(raw_path / "product_category_name_translation.csv")
    orders = pd.read_csv(raw_path / "olist_orders_dataset.csv")
    order_items = pd.read_csv(raw_path / "olist_order_items_dataset.csv")
    payments = pd.read_csv(raw_path / "olist_order_payments_dataset.csv")
    reviews = pd.read_csv(raw_path / "olist_order_reviews_dataset.csv")
    geolocation = pd.read_csv(raw_path / "olist_geolocation_dataset.csv")

    # 2. Transform products & attach English category translation
    products = products.rename(
        columns={
            "product_name_lenght": "product_name_length",
            "product_description_lenght": "product_description_length",
        }
    )
    products = products.merge(translation, on="product_category_name", how="left")
    products["product_category_name_english"] = products["product_category_name_english"].fillna(
        products["product_category_name"].fillna("uncategorized")
    )

    # 3. Parse datetime columns
    order_date_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for col in order_date_cols:
        if col in orders.columns:
            orders[col] = pd.to_datetime(orders[col], errors="coerce")

    if "shipping_limit_date" in order_items.columns:
        order_items["shipping_limit_date"] = pd.to_datetime(
            order_items["shipping_limit_date"], errors="coerce"
        )

    for col in ("review_creation_date", "review_answer_timestamp"):
        if col in reviews.columns:
            reviews[col] = pd.to_datetime(reviews[col], errors="coerce")

    # 4. Deduplicate composite keys & build geolocation centroids
    reviews = reviews.drop_duplicates(subset=["review_id", "order_id"])
    payments = payments.drop_duplicates(subset=["order_id", "payment_sequential"])
    order_items = order_items.drop_duplicates(subset=["order_id", "order_item_id"])

    geo_centroids = (
        geolocation.groupby("geolocation_zip_code_prefix", as_index=False)
        .agg(
            lat=("geolocation_lat", "mean"),
            lng=("geolocation_lng", "mean"),
            city=("geolocation_city", "first"),
            state=("geolocation_state", "first"),
        )
        .rename(columns={"geolocation_zip_code_prefix": "zip_code_prefix"})
    )

    # 5. Create schema & load tables in dependency order
    Base.metadata.create_all(eng)
    with eng.begin() as conn:
        _clear_tables(conn, dialect_name)

    _write_df(geo_centroids, "geolocation_centroids", eng, dialect_name)
    _write_df(customers, "customers", eng, dialect_name)
    _write_df(sellers, "sellers", eng, dialect_name)
    _write_df(products, "products", eng, dialect_name)
    _write_df(orders, "orders", eng, dialect_name)
    _write_df(order_items, "order_items", eng, dialect_name)
    _write_df(payments, "payments", eng, dialect_name)
    _write_df(reviews, "order_reviews", eng, dialect_name)

    counts = {
        "geolocation_centroids": len(geo_centroids),
        "customers": len(customers),
        "sellers": len(sellers),
        "products": len(products),
        "orders": len(orders),
        "order_items": len(order_items),
        "payments": len(payments),
        "order_reviews": len(reviews),
    }
    print("ETL COMPLETED SUCCESSFULLY:", counts)
    return counts


if __name__ == "__main__":
    run_etl()
