# Olist Brazilian E-Commerce Business Intelligence System

An end-to-end Business Intelligence, Marketplace Operations, and Predictive Analytics platform modeled around **Olist** (Brazil's largest multi-seller e-commerce marketplace enabler), built with **PostgreSQL / SQLAlchemy**, **FastAPI**, **WebSockets**, **Prophet**, **Scikit-learn KMeans**, **Flask**, and a static **GitHub Pages** showcase.

---

## Real-World Company Case Study: Olist Marketplace

Olist connects 3,000+ small and medium-sized Brazilian merchants to major marketplaces across 27 states. Using all **9 relational Olist CSV datasets** (~100,000 orders), this platform solves real operational and executive BI questions:

- **Executive Marketplace Health**: **R$ 16.01M** GMV across **99,441 orders**, **96,096 unique shoppers**, **3,095 active sellers**, **R$ 160.99 AOV**, and **4.09/5.0** average review score.
- **Delivery SLA vs. Customer Satisfaction**: **91.89%** of orders arrive on time, while severely delayed orders (>5 days late) cause review scores to plummet — surfaced directly in the Sellers & Delivery SLA module.
- **Customer Retention Bottleneck**: Only **3.12%** of shoppers make repeat purchases — addressed via log-scaled **RFM KMeans Segmentation** (*Champions*, *Loyal Customers*, *Potential Loyalists*, *At Risk*).
- **Demand & Cashflow Planning**: **Prophet** time-series forecasting with 30/60/90-day confidence bands and caching (invalidated automatically upon live CSV order ingestion).
- **Brazil Geographic Logistics**: State-level GMV, delivery lead time, and late-delivery rates mapped over 19,015 aggregated geolocation centroids.

---

## Project Structure

```text
E-Commerce Business Intelligence System/
├── docs/                              # GitHub Pages Interactive Showcase (Snapshot + Live API mode)
├── ecommerce-bi-system/
│   ├── backend/app/
│   │   ├── api/routes/                # dashboard, sales, operations, customers, forecasting
│   │   ├── core/                      # env-aware config & SQLAlchemy engine (Postgres + SQLite)
│   │   ├── models/                    # 8 relational ORM tables (incl. Seller, OrderReview, GeolocationCentroid)
│   │   ├── services/                  # KPIs, Sales, Seller/Geo SLA, RFM KMeans, cached Prophet, CSV upsert
│   │   ├── etl.py                     # 9-CSV Olist ETL pipeline
│   │   ├── export_snapshot.py         # Generates docs/data/olist_snapshot.json from DB
│   │   └── main.py                    # FastAPI app with lifespan, healthcheck, CORS, WebSocket
│   ├── frontend/                      # Flask + Jinja2 + Chart.js multi-page dashboard
│   ├── sql/                           # schema.sql, warehouse.sql (views/indexes), kpis.sql
│   ├── notebooks/                     # eda.ipynb, segmentation.ipynb, forecasting.ipynb
│   └── tests/                         # Automated pytest suite
├── requirements.txt
└── .env.example
```

---

## Quick Start (Local)

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
2. **Download Olist CSVs** into `ecommerce-bi-system/data/raw/` (9 CSV files from the [Olist dataset](https://github.com/kushmithareddy/Brazilian-E-Commerce-Public-Dataset-by-Olist)).
3. **Run ETL** (uses SQLite by default if `DB_ENGINE` is unset, or PostgreSQL when configured in `.env`):
   ```bash
   python ecommerce-bi-system/backend/app/etl.py
   ```
4. **Start FastAPI Backend**:
   ```bash
   uvicorn backend.app.main:app --app-dir ecommerce-bi-system --reload --port 8000
   ```
5. **Start Flask Frontend**:
   ```bash
   python ecommerce-bi-system/frontend/app.py
   ```
   Open `http://localhost:5000` (or `http://localhost:8000/docs` for Swagger API docs, `http://localhost:8000/showcase` for the unified showcase).

6. **Run Tests**:
   ```bash
   pytest ecommerce-bi-system/tests -v
   ```

---

## GitHub Pages Showcase

The `docs/` directory contains a self-contained static dashboard backed by `docs/data/olist_snapshot.json` (generated from all 99,441 Olist orders).  
To publish it directly from GitHub:
1. Go to **Settings > Pages > Build and deployment**.
2. Select **Deploy from a branch** -> Branch **`main`**, Folder **`/docs`**, and click **Save**.
3. Optionally pass `?api=https://your-backend-url` in the browser to switch from Snapshot Mode to a live FastAPI + WebSocket backend.

---

## Resume Showcase Bullets

- **Architected an end-to-end E-Commerce BI & Marketplace Analytics platform** around the 9-table **Olist** dataset (99,441 orders, R$ 16.01M GMV, 3,095 sellers) using **PostgreSQL Star Schema**, **SQLAlchemy**, and **FastAPI**.
- **Engineered customer retention & demand ML pipelines**: KMeans RFM segmentation across 96k unique shoppers and cached **Prophet** daily GMV forecasting with automatic cache invalidation on live CSV ingestion.
- **Built real-time operational telemetry**: WebSocket KPI broadcasting, seller SLA scorecards, and 27-state Brazilian logistics analytics demonstrating the review-score drop caused by late deliveries.
- **Verified with automated testing**: End-to-end `pytest` suite covering ETL, KPI queries, RFM edge cases, forecasting, CSV foreign-key upserts, and frontend routes.
