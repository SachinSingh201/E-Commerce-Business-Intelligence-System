# Olist E-Commerce BI System (`ecommerce-bi-system`)

See the root [README.md](../README.md) and [Oracle Cloud + GitHub Pages Guide](../deploy/oracle-cloud/DEPLOY.md) for full architecture, deployment, and resume highlights.

## Local Run Commands

1. **Run ETL (populates PostgreSQL if `DB_ENGINE=postgresql`, or SQLite `data/olist_bi.db` by default):**
   ```bash
   python backend/app/etl.py
   ```
2. **Start FastAPI Backend (`http://localhost:8000`):**
   ```bash
   uvicorn backend.app.main:app --reload --port 8000
   ```
3. **Start Flask Frontend (`http://localhost:5000`):**
   ```bash
   python frontend/app.py
   ```
4. **Refresh GitHub Pages Snapshot (`../docs/data/olist_snapshot.json`):**
   ```bash
   python backend/app/export_snapshot.py
   ```
5. **Run Automated Tests:**
   ```bash
   pytest tests -v
   ```
