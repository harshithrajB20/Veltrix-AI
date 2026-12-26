
-- VELTRIX AI
-- Module 05: Seller Performance Analytics

USE veltrix_ai;

-- 1. Seller performance overview

SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,
    COUNT(DISTINCT o.order_id) AS delivered_orders,
    COUNT(i.order_id) AS items_sold,
    COUNT(DISTINCT i.product_id) AS products_sold,
    COALESCE(SUM(i.price), 0) AS merchandise_value,
    COALESCE(SUM(i.freight_value), 0) AS freight_value
FROM sellers s
LEFT JOIN (
    order_items i
    INNER JOIN orders o
        ON i.order_id = o.order_id
        AND o.order_status = 'delivered'
)
    ON s.seller_id = i.seller_id
GROUP BY s.seller_id, s.seller_city, s.seller_state
ORDER BY merchandise_value DESC;


-- 2. Top 100 sellers

WITH seller_sales AS (
    SELECT
        i.seller_id,
        COUNT(DISTINCT i.order_id) AS total_orders,
        COUNT(*) AS items_sold,
        SUM(i.price) AS merchandise_value
    FROM order_items i
    JOIN orders o ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY i.seller_id
)
SELECT
    DENSE_RANK() OVER (
        ORDER BY merchandise_value DESC
    ) AS seller_rank,
    seller_id,
    total_orders,
    items_sold,
    merchandise_value
FROM seller_sales
ORDER BY seller_rank, seller_id
LIMIT 100;


-- 3. Seller sales concentration

WITH seller_sales AS (
    SELECT
        i.seller_id,
        SUM(i.price) AS merchandise_value
    FROM order_items i
    JOIN orders o ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY i.seller_id
),
ranked AS (
    SELECT *,
        ROW_NUMBER() OVER (
            ORDER BY merchandise_value DESC, seller_id
        ) AS seller_rank,
        SUM(merchandise_value) OVER () AS total_sales,
        SUM(merchandise_value) OVER (
            ORDER BY merchandise_value DESC, seller_id
            ROWS UNBOUNDED PRECEDING
        ) AS cumulative_sales
    FROM seller_sales
)
SELECT
    seller_rank,
    seller_id,
    merchandise_value,
    ROUND(merchandise_value * 100.0 /
        NULLIF(total_sales, 0), 4) AS sales_share,
    ROUND(cumulative_sales * 100.0 /
        NULLIF(total_sales, 0), 2) AS cumulative_share,
    CASE
        WHEN cumulative_sales - merchandise_value
            < total_sales * 0.80
        THEN 'Core Seller'
        ELSE 'Long-tail Seller'
    END AS seller_segment
FROM ranked
ORDER BY seller_rank;


-- 4. Monthly seller growth

WITH monthly_sales AS (
    SELECT
        i.seller_id,
        CAST(DATE_FORMAT(
            o.order_purchase_timestamp, '%Y-%m-01'
        ) AS DATE) AS sales_month,
        COUNT(DISTINCT i.order_id) AS total_orders,
        SUM(i.price) AS merchandise_value
    FROM order_items i
    JOIN orders o ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
        AND o.order_purchase_timestamp >= '2017-01-01'
        AND o.order_purchase_timestamp < '2018-09-01'
    GROUP BY i.seller_id, sales_month
),
growth AS (
    SELECT *,
        LAG(sales_month) OVER (
            PARTITION BY seller_id ORDER BY sales_month
        ) AS previous_month,
        LAG(merchandise_value) OVER (
            PARTITION BY seller_id ORDER BY sales_month
        ) AS previous_sales,
        LAG(total_orders) OVER (
            PARTITION BY seller_id ORDER BY sales_month
        ) AS previous_orders
    FROM monthly_sales
)
SELECT *,
    CASE
        WHEN TIMESTAMPDIFF(
            MONTH, previous_month, sales_month
        ) = 1 AND previous_orders >= 10
        THEN ROUND(
            (merchandise_value - previous_sales)
            * 100.0 / NULLIF(previous_sales, 0), 2
        )
        ELSE NULL
    END AS mom_growth_percentage
FROM growth
ORDER BY seller_id, sales_month;


-- 5. Seller delivery performance

WITH seller_orders AS (
    SELECT DISTINCT seller_id, order_id
    FROM order_items
)
SELECT
    so.seller_id,
    COUNT(*) AS evaluated_orders,
    ROUND(AVG(TIMESTAMPDIFF(
        SECOND,
        o.order_purchase_timestamp,
        o.order_delivered_customer_date
    ) / 86400.0), 2) AS average_delivery_days,
    SUM(CASE WHEN DATE(o.order_delivered_customer_date)
        > DATE(o.order_estimated_delivery_date)
        THEN 1 ELSE 0 END) AS late_orders,
    ROUND(AVG(CASE
        WHEN DATE(o.order_delivered_customer_date)
        <= DATE(o.order_estimated_delivery_date)
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS on_time_delivery_rate
FROM seller_orders so
JOIN orders o ON so.order_id = o.order_id
WHERE o.order_status = 'delivered'
    AND o.order_delivered_customer_date IS NOT NULL
    AND o.order_estimated_delivery_date IS NOT NULL
    AND o.order_delivered_customer_date
        >= o.order_purchase_timestamp
GROUP BY so.seller_id
ORDER BY evaluated_orders DESC;


-- 6. Seller customer satisfaction

WITH seller_orders AS (
    SELECT DISTINCT seller_id, order_id
    FROM order_items
),
order_reviews AS (
    SELECT order_id, AVG(review_score) AS review_score
    FROM reviews
    GROUP BY order_id
)
SELECT
    so.seller_id,
    COUNT(*) AS reviewed_orders,
    ROUND(AVG(r.review_score), 2) AS average_review_score,
    ROUND(AVG(CASE WHEN r.review_score <= 2
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS negative_review_rate
FROM seller_orders so
JOIN orders o ON so.order_id = o.order_id
JOIN order_reviews r ON so.order_id = r.order_id
WHERE o.order_status = 'delivered'
GROUP BY so.seller_id
ORDER BY reviewed_orders DESC;


-- 7. Seller cancellation exposure

WITH seller_orders AS (
    SELECT DISTINCT seller_id, order_id
    FROM order_items
)
SELECT
    so.seller_id,
    COUNT(*) AS associated_orders,
    SUM(CASE WHEN o.order_status = 'canceled'
        THEN 1 ELSE 0 END) AS canceled_orders,
    SUM(CASE WHEN o.order_status = 'unavailable'
        THEN 1 ELSE 0 END) AS unavailable_orders,
    ROUND(AVG(CASE WHEN o.order_status = 'canceled'
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS cancellation_rate
FROM seller_orders so
JOIN orders o ON so.order_id = o.order_id
GROUP BY so.seller_id
ORDER BY cancellation_rate DESC, associated_orders DESC;


-- 8. Seller geographic performance

SELECT
    s.seller_state,
    COUNT(DISTINCT s.seller_id) AS active_sellers,
    COUNT(DISTINCT i.order_id) AS delivered_orders,
    COUNT(*) AS items_sold,
    SUM(i.price) AS merchandise_value,
    SUM(i.freight_value) AS freight_value
FROM sellers s
JOIN order_items i ON s.seller_id = i.seller_id
JOIN orders o ON i.order_id = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY s.seller_state
ORDER BY merchandise_value DESC;


-- 9. Seller portfolio diversity

SELECT
    i.seller_id,
    COUNT(DISTINCT i.product_id) AS products_sold,
    COUNT(DISTINCT p.product_category_name)
        AS categories_sold,
    COUNT(*) AS items_sold,
    SUM(i.price) AS merchandise_value
FROM order_items i
JOIN orders o ON i.order_id = o.order_id
JOIN products p ON i.product_id = p.product_id
WHERE o.order_status = 'delivered'
GROUP BY i.seller_id
ORDER BY merchandise_value DESC;


-- 10. Seller performance scorecard

WITH seller_sales AS (
    SELECT
        i.seller_id,
        COUNT(DISTINCT i.order_id) AS delivered_orders,
        SUM(i.price) AS merchandise_value
    FROM order_items i
    JOIN orders o ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY i.seller_id
),
seller_orders AS (
    SELECT DISTINCT seller_id, order_id
    FROM order_items
),
order_reviews AS (
    SELECT order_id, AVG(review_score) AS review_score
    FROM reviews
    GROUP BY order_id
),
quality AS (
    SELECT
        so.seller_id,
        COUNT(r.order_id) AS reviewed_orders,
        AVG(r.review_score) AS average_review_score,
        SUM(CASE
            WHEN o.order_delivered_customer_date
                >= o.order_purchase_timestamp
            AND o.order_estimated_delivery_date IS NOT NULL
            THEN 1 ELSE 0 END) AS evaluated_deliveries,
        AVG(CASE
            WHEN o.order_delivered_customer_date
                >= o.order_purchase_timestamp
            AND o.order_estimated_delivery_date IS NOT NULL
            THEN CASE
                WHEN DATE(o.order_delivered_customer_date)
                    <= DATE(o.order_estimated_delivery_date)
                THEN 1.0 ELSE 0.0 END
            ELSE NULL END) * 100 AS on_time_rate
    FROM seller_orders so
    JOIN orders o ON so.order_id = o.order_id
    LEFT JOIN order_reviews r ON so.order_id = r.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY so.seller_id
),
scores AS (
    SELECT
        s.seller_id,
        s.delivered_orders,
        s.merchandise_value,
        q.reviewed_orders,
        q.evaluated_deliveries,
        ROUND(q.average_review_score, 2)
            AS average_review_score,
        ROUND(q.on_time_rate, 2) AS on_time_delivery_rate,
        CASE
            WHEN s.delivered_orders >= 30
                AND q.reviewed_orders >= 20
                AND q.evaluated_deliveries >= 20
            THEN ROUND(
                (q.average_review_score - 1) / 4 * 50
                + q.on_time_rate * 0.50, 2
            )
            ELSE NULL
        END AS performance_score
    FROM seller_sales s
    JOIN quality q ON s.seller_id = q.seller_id
)
SELECT *,
    CASE
        WHEN performance_score IS NULL
            THEN 'Insufficient Data'
        WHEN performance_score >= 85
            THEN 'Excellent'
        WHEN performance_score >= 70
            THEN 'Good'
        WHEN performance_score >= 55
            THEN 'Needs Improvement'
        ELSE 'High Risk'
    END AS seller_status
FROM scores
ORDER BY performance_score DESC, seller_id;
