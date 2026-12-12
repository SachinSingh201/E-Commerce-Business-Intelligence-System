# Power BI Real-Time Integration Guide

This guide explains how to connect Power BI to your E-Commerce BI System database with real-time updates.

## 1. Prerequisites
- **Power BI Desktop** installed.
- **Npgsql** (PostgreSQL .NET provider) installed on your machine.
- Database credentials (from `backend/app/core/config.py`):
  - **Host:** `localhost`
  - **Port:** `5432`
  - **Database:** `ecommerce_bi`
  - **User:** `ecommerce_user`
  - **Password:** `root123`

## 2. Connect to Database
1. Open Power BI Desktop.
2. Go to **Get Data** -> **PostgreSQL database**.
3. Enter the **Server** (`localhost:5432`) and **Database** (`ecommerce_bi`).
4. **CRITICAL:** Under **Data Connectivity mode**, select **DirectQuery**.
   - *Why?* DirectQuery does not import data; it queries the database every time a visual is refreshed, allowing for real-time updates.
5. Click **OK**.
6. Enter your database username and password when prompted.

## 3. Enable Real-Time (Auto-Refresh)
Power BI visuals don't refresh by themselves unless you tell them to.
1. Once your report is built, go to the **Format** pane (paint roller icon) on the right.
2. Select **Page refresh**.
3. Toggle it to **On**.
4. Set the **Refresh interval** to a low value (e.g., `5 Seconds`).
5. Power BI will now automatically re-run its queries against PostgreSQL every 5 seconds.

## 4. Recommended Visuals
- **Card:** Total Revenue (`SUM(payment_value)`).
- **Line Chart:** Sales Trend (Axis: `order_purchase_timestamp`, Values: `SUM(payment_value)`).
- **Pie Chart:** Category Distribution.
- **Map:** Geo Analytics using `customer_city` and `customer_state`.

## 6. Power BI Integration & API Keys

Whether you need an API key depends on how you want to integrate Power BI:

### Option A: Power BI Desktop (Local Analysis)
- **API Key Required?** NO.
- **How it works:** You connect Power BI Desktop directly to your PostgreSQL database using the credentials provided in Section 1.
- **Use Case:** Individual analysis and report building.

### Option B: Power BI Service (Cloud Sharing)
- **API Key Required?** NO.
- **How it works:** You publish your report to the Power BI Service (app.powerbi.com). You need a **Power BI Pro** license. To refresh data from a local database, you must install the **On-premises data gateway**.
- **Use Case:** Sharing reports with team members within the Power BI portal.

### Option C: Power BI Embedded (Integration into this Web App)
- **API Key Required?** **YES.**
- **How it works:** To embed the dashboard directly inside this Flask/FastAPI application, you need to use the Power BI REST APIs and the Power BI JavaScript SDK.
- **Requirements:**
  1. **Azure Active Directory (Azure AD) Service Principal:** You need to register an app in Azure to get a `Client ID` and `Client Secret` (the "API Key").
  2. **Power BI Capacity:** (A SKU or EM SKU) or a Power BI Pro license for testing.
  3. **Workspace ID & Report ID:** Specifically for the report you want to embed.
- **API Keys needed:**
  - `Tenant ID`
  - `Client ID` (Application ID)
  - `Client Secret` (The API Key)

---

## 7. Automated Dashboard Generation
With the new **CSV Upload** feature:
1. Upload your sales CSV through the web interface.
2. The data is saved to the PostgreSQL `orders`, `order_items`, and `payments` tables.
3. If your Power BI report is set to **DirectQuery** and **Page Refresh** is enabled (Section 3), the dashboard visuals will update automatically within seconds of the upload.
