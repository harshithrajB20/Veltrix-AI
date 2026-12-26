
-- VELTRIX AI
-- Module 08: Geographic Market Intelligence

USE veltrix_ai;

-- 1. Regional market performance

SELECT
    c.customer_state,
    COUNT(DISTINCT c.customer_unique_id)
        AS unique_customers,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(*) AS items_sold,
    SUM(i.price) AS merchandise_value,
    SUM(i.freight_value) AS freight_value
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN order_items i ON o.order_id = i.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_state
ORDER BY merchandise_value DESC;


-- 2. Top 50 cities

SELECT
    c.customer_state,
    c.customer_city,
    COUNT(DISTINCT c.customer_unique_id)
        AS unique_customers,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(i.price) AS merchandise_value
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN order_items i ON o.order_id = i.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_state, c.customer_city
ORDER BY merchandise_value DESC,
    c.customer_state, c.customer_city
LIMIT 50;


-- 3. Regional sales contribution

WITH state_sales AS (
    SELECT
        c.customer_state,
        SUM(i.price) AS merchandise_value
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN order_items i ON o.order_id = i.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_state
)
SELECT
    DENSE_RANK() OVER (
        ORDER BY merchandise_value DESC
    ) AS state_rank,
    customer_state,
    merchandise_value,
    ROUND(
        merchandise_value * 100.0 /
        NULLIF(SUM(merchandise_value) OVER (), 0),
        2
    ) AS sales_share
FROM state_sales
ORDER BY state_rank;


-- 4. Regional average order value

WITH order_values AS (
    SELECT
        order_id,
        SUM(price) AS merchandise_value
    FROM order_items
    GROUP BY order_id
)
SELECT
    c.customer_state,
    COUNT(*) AS total_orders,
    SUM(v.merchandise_value) AS merchandise_value,
    ROUND(AVG(v.merchandise_value), 2)
        AS average_order_value
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN order_values v ON o.order_id = v.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_state
ORDER BY average_order_value DESC;


-- 5. Regional repeat purchase behaviour

WITH customer_activity AS (
    SELECT
        c.customer_state,
        c.customer_unique_id,
        COUNT(*) AS total_orders
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_state, c.customer_unique_id
)
SELECT
    customer_state,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN total_orders > 1
        THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(AVG(CASE WHEN total_orders > 1
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS repeat_purchase_rate
FROM customer_activity
GROUP BY customer_state
ORDER BY repeat_purchase_rate DESC;


-- 6. Regional monthly sales trends

WITH monthly_sales AS (
    SELECT
        c.customer_state,
        CAST(DATE_FORMAT(
            o.order_purchase_timestamp, '%Y-%m-01'
        ) AS DATE) AS sales_month,
        COUNT(DISTINCT o.order_id) AS total_orders,
        SUM(i.price) AS merchandise_value
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN order_items i ON o.order_id = i.order_id
    WHERE o.order_status = 'delivered'
        AND o.order_purchase_timestamp >= '2017-01-01'
        AND o.order_purchase_timestamp < '2018-09-01'
    GROUP BY c.customer_state, sales_month
),
growth AS (
    SELECT *,
        LAG(sales_month) OVER (
            PARTITION BY customer_state
            ORDER BY sales_month
        ) AS previous_month,
        LAG(merchandise_value) OVER (
            PARTITION BY customer_state
            ORDER BY sales_month
        ) AS previous_sales,
        LAG(total_orders) OVER (
            PARTITION BY customer_state
            ORDER BY sales_month
        ) AS previous_orders
    FROM monthly_sales
)
SELECT *,
    CASE
        WHEN TIMESTAMPDIFF(
            MONTH, previous_month, sales_month
        ) = 1
        AND previous_orders >= 10
        THEN ROUND(
            (merchandise_value - previous_sales)
            * 100.0 / NULLIF(previous_sales, 0), 2
        )
        ELSE NULL
    END AS mom_growth_percentage
FROM growth
ORDER BY customer_state, sales_month;


-- 7. Top three categories per state

WITH category_sales AS (
    SELECT
        c.customer_state,
        cat.product_category_name_english AS category,
        COUNT(*) AS items_sold,
        SUM(i.price) AS merchandise_value
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN order_items i ON o.order_id = i.order_id
    JOIN products p ON i.product_id = p.product_id
    JOIN categories cat ON p.product_category_name =
        cat.product_category_name
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_state, category
),
ranked AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY customer_state
            ORDER BY merchandise_value DESC, category
        ) AS category_rank
    FROM category_sales
)
SELECT *
FROM ranked
WHERE category_rank <= 3
ORDER BY customer_state, category_rank;


-- 8. Interstate marketplace trade

SELECT
    s.seller_state,
    c.customer_state,
    CASE
        WHEN s.seller_state = c.customer_state
        THEN 'Same State'
        ELSE 'Interstate'
    END AS route_type,
    COUNT(*) AS items_sold,
    COUNT(DISTINCT o.order_id) AS associated_orders,
    SUM(i.price) AS merchandise_value,
    SUM(i.freight_value) AS freight_value
FROM order_items i
JOIN orders o ON i.order_id = o.order_id
JOIN sellers s ON i.seller_id = s.seller_id
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered'
GROUP BY s.seller_state, c.customer_state, route_type
ORDER BY merchandise_value DESC;


-- 9. Regional market opportunity indicators

WITH order_values AS (
    SELECT order_id, SUM(price) AS merchandise_value
    FROM order_items
    GROUP BY order_id
),
regional AS (
    SELECT
        c.customer_state,
        COUNT(*) AS total_orders,
        COUNT(DISTINCT c.customer_unique_id)
            AS unique_customers,
        SUM(v.merchandise_value) AS merchandise_value,
        AVG(v.merchandise_value) AS average_order_value
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    JOIN order_values v ON o.order_id = v.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_state
),
benchmark AS (
    SELECT
        SUM(merchandise_value) /
        NULLIF(SUM(total_orders), 0) AS overall_aov
    FROM regional
)
SELECT
    r.customer_state,
    r.total_orders,
    r.unique_customers,
    r.merchandise_value,
    ROUND(r.average_order_value, 2)
        AS average_order_value,
    ROUND(b.overall_aov, 2) AS benchmark_aov,
    CASE
        WHEN r.total_orders < 100
            THEN 'Insufficient Volume'
        WHEN r.total_orders >= 5000
            THEN 'Established Market'
        WHEN r.average_order_value > b.overall_aov
            THEN 'Expansion Candidate'
        ELSE 'Development Market'
    END AS market_segment
FROM regional r
CROSS JOIN benchmark b
ORDER BY r.merchandise_value DESC;


-- 10. Geographic coordinates for dashboard

WITH zip_coordinates AS (
    SELECT
        geolocation_zip_code_prefix AS zip_prefix,
        geolocation_state AS customer_state,
        AVG(geolocation_lat) AS latitude,
        AVG(geolocation_lng) AS longitude
    FROM geolocation
    WHERE geolocation_lat BETWEEN -34 AND 6
        AND geolocation_lng BETWEEN -74 AND -28
    GROUP BY geolocation_zip_code_prefix,
        geolocation_state
),
zip_sales AS (
    SELECT
        c.customer_zip_code_prefix AS zip_prefix,
        c.customer_state,
        COUNT(DISTINCT o.order_id) AS total_orders,
        SUM(i.price) AS merchandise_value
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN order_items i ON o.order_id = i.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_zip_code_prefix,
        c.customer_state
)
SELECT
    s.zip_prefix,
    s.customer_state,
    ROUND(g.latitude, 6) AS latitude,
    ROUND(g.longitude, 6) AS longitude,
    s.total_orders,
    s.merchandise_value,
    CASE
        WHEN g.zip_prefix IS NULL THEN 'Unmapped'
        ELSE 'Mapped'
    END AS mapping_status
FROM zip_sales s
LEFT JOIN zip_coordinates g
    ON s.zip_prefix = g.zip_prefix
    AND s.customer_state = g.customer_state
ORDER BY s.merchandise_value DESC;
