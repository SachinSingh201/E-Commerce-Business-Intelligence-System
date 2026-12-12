-- Core Olist Marketplace Business Intelligence SQL Queries (PostgreSQL)

-- 1. Executive KPI Summary
SELECT
    ROUND(SUM(p.payment_value)::numeric, 2) AS total_gmv_brl,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(DISTINCT c.customer_unique_id) AS unique_customers,
    ROUND((SUM(p.payment_value) / NULLIF(COUNT(DISTINCT o.order_id), 0))::numeric, 2) AS avg_order_value
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN payments p ON o.order_id = p.order_id;

-- 2. Monthly Revenue & MoM Growth
WITH monthly AS (
    SELECT
        DATE_TRUNC('month', o.order_purchase_timestamp) AS month_start,
        SUM(p.payment_value) AS gmv,
        COUNT(DISTINCT o.order_id) AS orders
    FROM orders o
    JOIN payments p ON o.order_id = p.order_id
    GROUP BY 1
)
SELECT
    TO_CHAR(month_start, 'YYYY-MM') AS month,
    ROUND(gmv::numeric, 2) AS gmv,
    orders,
    ROUND(((gmv - LAG(gmv) OVER (ORDER BY month_start)) / NULLIF(LAG(gmv) OVER (ORDER BY month_start), 0) * 100)::numeric, 2) AS mom_growth_pct
FROM monthly
ORDER BY month_start;

-- 3. Top 10 Product Categories (English)
SELECT
    COALESCE(pr.product_category_name_english, pr.product_category_name, 'uncategorized') AS category,
    COUNT(*) AS items_sold,
    ROUND(SUM(oi.price)::numeric, 2) AS gmv
FROM order_items oi
JOIN products pr ON oi.product_id = pr.product_id
GROUP BY 1
ORDER BY gmv DESC
LIMIT 10;

-- 4. Delivery Delay Impact on Customer Review Score
SELECT
    CASE
        WHEN o.order_delivered_customer_date <= o.order_estimated_delivery_date - INTERVAL '3 days' THEN 'Early (>3d)'
        WHEN o.order_delivered_customer_date <= o.order_estimated_delivery_date THEN 'On Time (0-3d)'
        WHEN o.order_delivered_customer_date <= o.order_estimated_delivery_date + INTERVAL '5 days' THEN 'Slightly Late (1-5d)'
        ELSE 'Severely Late (>5d)'
    END AS sla_bucket,
    COUNT(*) AS reviewed_orders,
    ROUND(AVG(r.review_score)::numeric, 2) AS avg_review_score
FROM orders o
JOIN order_reviews r ON o.order_id = r.order_id
WHERE o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL
GROUP BY 1
ORDER BY avg_review_score DESC;

-- 5. Top 15 Seller Scorecard
SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,
    COUNT(DISTINCT oi.order_id) AS orders,
    ROUND(SUM(oi.price)::numeric, 2) AS gmv,
    ROUND((SUM(oi.freight_value) / NULLIF(SUM(oi.price), 0) * 100)::numeric, 1) AS freight_ratio_pct,
    ROUND(AVG(r.review_score)::numeric, 2) AS avg_review_score
FROM sellers s
JOIN order_items oi ON s.seller_id = oi.seller_id
JOIN orders o ON oi.order_id = o.order_id
LEFT JOIN order_reviews r ON o.order_id = r.order_id
GROUP BY s.seller_id, s.seller_city, s.seller_state
ORDER BY gmv DESC
LIMIT 15;

-- 6. RFM Customer Base Features
WITH max_dt AS (SELECT MAX(order_purchase_timestamp) AS latest FROM orders)
SELECT
    c.customer_unique_id,
    EXTRACT(DAY FROM (max_dt.latest - MAX(o.order_purchase_timestamp)))::int AS recency_days,
    COUNT(DISTINCT o.order_id) AS frequency,
    ROUND(SUM(p.payment_value)::numeric, 2) AS monetary
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN payments p ON o.order_id = p.order_id
CROSS JOIN max_dt
GROUP BY c.customer_unique_id, max_dt.latest;
