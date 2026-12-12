import io
from datetime import datetime
import pandas as pd
from sqlalchemy.orm import Session
from ..models.customer import Customer
from ..models.order import Order
from ..models.order_item import OrderItem
from ..models.payment import Payment
from ..models.product import Product
from ..models.seller import Seller
from .forecast_service import ForecastService


class UploadService:
    @staticmethod
    def process_sales_csv(db: Session, file_content: bytes) -> dict:
        df = pd.read_csv(io.BytesIO(file_content))

        required_columns = ["order_id", "customer_id", "product_id", "price", "payment_value"]
        for col in required_columns:
            if col not in df.columns:
                raise ValueError(f"Missing required column: {col}")

        if "order_status" not in df.columns:
            df["order_status"] = "delivered"
        if "order_purchase_timestamp" not in df.columns:
            df["order_purchase_timestamp"] = datetime.utcnow()
        else:
            df["order_purchase_timestamp"] = pd.to_datetime(
                df["order_purchase_timestamp"], errors="coerce"
            ).fillna(datetime.utcnow())

        if "payment_type" not in df.columns:
            df["payment_type"] = "credit_card"

        success_count = 0
        errors = []

        for _, row in df.iterrows():
            order_id = str(row["order_id"]).strip()
            customer_id = str(row["customer_id"]).strip()
            product_id = str(row["product_id"]).strip()
            seller_id = (
                str(row["seller_id"]).strip()
                if "seller_id" in df.columns and pd.notna(row.get("seller_id"))
                else None
            )

            try:
                # 1. Ensure Customer exists (prevents FK violation on orders.customer_id)
                customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
                if not customer:
                    customer = Customer(
                        customer_id=customer_id,
                        customer_unique_id=str(row.get("customer_unique_id") or customer_id),
                        customer_zip_code_prefix=int(row["customer_zip_code_prefix"])
                        if pd.notna(row.get("customer_zip_code_prefix"))
                        else 1000,
                        customer_city=str(row.get("customer_city") or "sao paulo"),
                        customer_state=str(row.get("customer_state") or "SP"),
                    )
                    db.add(customer)
                    db.flush()

                # 2. Ensure Product exists (prevents FK violation on order_items.product_id)
                product = db.query(Product).filter(Product.product_id == product_id).first()
                if not product:
                    cat_raw = str(row.get("product_category_name") or "general_merchandise")
                    cat_en = str(row.get("product_category_name_english") or cat_raw)
                    product = Product(
                        product_id=product_id,
                        product_category_name=cat_raw,
                        product_category_name_english=cat_en,
                    )
                    db.add(product)
                    db.flush()

                # 3. Ensure Seller exists when seller_id is supplied
                if seller_id:
                    seller = db.query(Seller).filter(Seller.seller_id == seller_id).first()
                    if not seller:
                        seller = Seller(
                            seller_id=seller_id,
                            seller_city=str(row.get("seller_city") or "sao paulo"),
                            seller_state=str(row.get("seller_state") or "SP"),
                        )
                        db.add(seller)
                        db.flush()

                # 4. Create Order if not exists
                order = db.query(Order).filter(Order.order_id == order_id).first()
                purchase_ts = row["order_purchase_timestamp"]
                if hasattr(purchase_ts, "to_pydatetime"):
                    purchase_ts = purchase_ts.to_pydatetime()

                if not order:
                    order = Order(
                        order_id=order_id,
                        customer_id=customer_id,
                        order_status=str(row["order_status"]),
                        order_purchase_timestamp=purchase_ts,
                    )
                    db.add(order)
                    db.flush()

                # 5. Create Order Item if not exists
                existing_item = (
                    db.query(OrderItem)
                    .filter(OrderItem.order_id == order_id, OrderItem.product_id == product_id)
                    .first()
                )
                if not existing_item:
                    item_count = db.query(OrderItem).filter(OrderItem.order_id == order_id).count()
                    order_item = OrderItem(
                        order_id=order_id,
                        order_item_id=item_count + 1,
                        product_id=product_id,
                        seller_id=seller_id,
                        price=float(row["price"]),
                        freight_value=float(row["freight_value"])
                        if "freight_value" in df.columns and pd.notna(row.get("freight_value"))
                        else 0.0,
                        shipping_limit_date=purchase_ts,
                    )
                    db.add(order_item)

                # 6. Create Payment if not exists
                existing_payment = (
                    db.query(Payment)
                    .filter(
                        Payment.order_id == order_id,
                        Payment.payment_type == str(row["payment_type"]),
                    )
                    .first()
                )
                if not existing_payment:
                    seq_count = db.query(Payment).filter(Payment.order_id == order_id).count()
                    payment = Payment(
                        order_id=order_id,
                        payment_sequential=seq_count + 1,
                        payment_type=str(row["payment_type"]),
                        payment_installments=int(row["payment_installments"])
                        if "payment_installments" in df.columns and pd.notna(row.get("payment_installments"))
                        else 1,
                        payment_value=float(row["payment_value"]),
                    )
                    db.add(payment)

                db.commit()
                success_count += 1
            except Exception as exc:
                db.rollback()
                errors.append(f"Error processing order {order_id}: {str(exc)}")

        if success_count > 0:
            ForecastService.invalidate_cache()

        return {
            "total": len(df),
            "success": success_count,
            "failed": len(errors),
            "errors": errors[:10],
        }
