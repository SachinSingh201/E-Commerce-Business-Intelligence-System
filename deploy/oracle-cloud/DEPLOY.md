# Deploying to GitHub Pages + Oracle Cloud (OCI Always Free)

## Part 1: Deploy the Interactive Showcase on GitHub Pages

1. Push this repository to GitHub (`main` or `master` branch).
   > Note: Raw Olist CSVs (`ecommerce-bi-system/data/raw/*.csv`) and local `.db` files are ignored by `.gitignore` so your repository stays lightweight. The precomputed snapshot (`docs/data/olist_snapshot.json`, ~80 KB) is included so GitHub Pages works immediately.
2. In your GitHub repository, go to **Settings > Pages > Build and deployment** and set **Source** to **GitHub Actions**.
3. The included workflow `.github/workflows/pages.yml` deploys `docs/` automatically to:
   `https://<your-github-username>.github.io/<repo-name>/`
4. Every chart, seller scorecard, Brazil geo map, RFM cluster breakdown, and Prophet forecast works out of the box in **Snapshot Mode**.

---

## Part 2: Deploy the Live Backend + PostgreSQL on Oracle Cloud (OCI Ampere A1)

### 1. Open OCI Firewall Ports
- In OCI Console (**VCN > Security Lists**): allow TCP `22`, `80`, `443` (and `8000` / `5000` only if testing without Caddy).
- On the Ubuntu VM:
  ```bash
  sudo ufw allow 22/tcp
  sudo ufw allow 80/tcp
  sudo ufw allow 443/tcp
  sudo ufw --force enable
  ```

### 2. Clone & Configure Environment
```bash
mkdir -p /home/ubuntu/apps && cd /home/ubuntu/apps
git clone https://github.com/<your-username>/<repo-name>.git E-Commerce-Business-Intelligence-System
cd E-Commerce-Business-Intelligence-System
cp .env.example .env
# Edit .env with strong DB_PASSWORD and CORS_ORIGINS=https://<your-github-username>.github.io
```

### 3. Option A — Deploy with Docker Compose (Recommended)
```bash
docker compose up -d --build
# Upload or copy Olist CSVs into ecommerce-bi-system/data/raw/ on the VM, then run ETL:
docker compose exec backend python backend/app/etl.py
```

### 3. Option B — Deploy Natively with systemd + Caddy SSL
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip && pip install -r requirements.txt

# Run ETL against local PostgreSQL
python ecommerce-bi-system/backend/app/etl.py

# Install systemd services & Caddy reverse proxy
sudo cp deploy/oracle-cloud/olist-bi-backend.service /etc/systemd/system/
sudo cp deploy/oracle-cloud/olist-bi-frontend.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now olist-bi-backend olist-bi-frontend

# Configure /etc/caddy/Caddyfile using deploy/oracle-cloud/Caddyfile and reload Caddy
sudo cp deploy/oracle-cloud/Caddyfile /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

---

## Part 3: Connect GitHub Pages to Your Live Oracle Cloud Backend

Open your GitHub Pages URL with `?api=https://olist-bi.yourdomain.com`:
```text
https://<your-github-username>.github.io/<repo-name>/?api=https://olist-bi.yourdomain.com
```
Or paste `https://olist-bi.yourdomain.com` into the top-bar input and click **Connect Live**. Your GitHub Pages UI will stream live KPIs and ingest new CSVs directly against your Oracle Cloud PostgreSQL database!
