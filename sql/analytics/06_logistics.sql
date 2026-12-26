
-- VELTRIX AI
-- Module 06: Logistics Intelligence

USE veltrix_ai;

-- 1. Delivery performance overview

SELECT
    COUNT(*) AS evaluated_deliveries,
    ROUND(AVG(TIMESTAMPDIFF(
        SECOND, order_purchase_timestamp,
        order_delivered_customer_date
    ) / 86400.0), 2) AS average_delivery_days,
    SUM(CASE WHEN DATE(order_delivered_customer_date)
        <= DATE(order_estimated_delivery_date)
        THEN 1 ELSE 0 END) AS on_time_orders,
    SUM(CASE WHEN DATE(order_delivered_customer_date)
        > DATE(order_estimated_delivery_date)
        THEN 1 ELSE 0 END) AS late_orders,
    ROUND(AVG(CASE
        WHEN DATE(order_delivered_customer_date)
        <= DATE(order_estimated_delivery_date)
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS on_time_rate
FROM orders
WHERE order_status = 'delivered'
    AND order_delivered_customer_date IS NOT NULL
    AND order_estimated_delivery_date IS NOT NULL
    AND order_delivered_customer_date
        >= order_purchase_timestamp;


-- 2. Monthly delivery performance

SELECT
    DATE_FORMAT(order_purchase_timestamp, '%Y-%m')
        AS sales_month,
    COUNT(*) AS evaluated_orders,
    ROUND(AVG(TIMESTAMPDIFF(
        SECOND, order_purchase_timestamp,
        order_delivered_customer_date
    ) / 86400.0), 2) AS average_delivery_days,
    ROUND(AVG(CASE
        WHEN DATE(order_delivered_customer_date)
        > DATE(order_estimated_delivery_date)
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS late_delivery_rate
FROM orders
WHERE order_status = 'delivered'
    AND order_delivered_customer_date IS NOT NULL
    AND order_estimated_delivery_date IS NOT NULL
    AND order_delivered_customer_date
        >= order_purchase_timestamp
GROUP BY sales_month
ORDER BY sales_month;


-- 3. Delivery performance by customer state

SELECT
    c.customer_state,
    COUNT(*) AS evaluated_orders,
    ROUND(AVG(TIMESTAMPDIFF(
        SECOND, o.order_purchase_timestamp,
        o.order_delivered_customer_date
    ) / 86400.0), 2) AS average_delivery_days,
    SUM(CASE
        WHEN DATE(o.order_delivered_customer_date)
        > DATE(o.order_estimated_delivery_date)
        THEN 1 ELSE 0 END) AS late_orders,
    ROUND(AVG(CASE
        WHEN DATE(o.order_delivered_customer_date)
        > DATE(o.order_estimated_delivery_date)
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS late_delivery_rate
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered'
    AND o.order_delivered_customer_date IS NOT NULL
    AND o.order_estimated_delivery_date IS NOT NULL
    AND o.order_delivered_customer_date
        >= o.order_purchase_timestamp
GROUP BY c.customer_state
ORDER BY late_delivery_rate DESC;


-- 4. Delivery speed distribution

WITH delivery_times AS (
    SELECT TIMESTAMPDIFF(
        SECOND, order_purchase_timestamp,
        order_delivered_customer_date
    ) / 86400.0 AS delivery_days
    FROM orders
    WHERE order_status = 'delivered'
        AND order_delivered_customer_date IS NOT NULL
        AND order_delivered_customer_date
            >= order_purchase_timestamp
),
segments AS (
    SELECT *,
        CASE
            WHEN delivery_days <= 3 THEN '0-3 days'
            WHEN delivery_days <= 7 THEN '3-7 days'
            WHEN delivery_days <= 14 THEN '7-14 days'
            WHEN delivery_days <= 30 THEN '14-30 days'
            ELSE 'Over 30 days'
        END AS delivery_segment
    FROM delivery_times
)
SELECT
    delivery_segment,
    COUNT(*) AS total_orders,
    ROUND(COUNT(*) * 100.0 /
        (SELECT COUNT(*) FROM segments), 2)
        AS order_percentage,
    ROUND(AVG(delivery_days), 2) AS average_delivery_days
FROM segments
GROUP BY delivery_segment
ORDER BY average_delivery_days;


-- 5. Delay severity distribution

WITH delayed_orders AS (
    SELECT DATEDIFF(
        order_delivered_customer_date,
        order_estimated_delivery_date
    ) AS delay_days
    FROM orders
    WHERE order_status = 'delivered'
        AND DATE(order_delivered_customer_date)
            > DATE(order_estimated_delivery_date)
        AND order_delivered_customer_date
            >= order_purchase_timestamp
),
segments AS (
    SELECT *,
        CASE
            WHEN delay_days <= 3 THEN '1-3 days'
            WHEN delay_days <= 7 THEN '4-7 days'
            WHEN delay_days <= 14 THEN '8-14 days'
            WHEN delay_days <= 30 THEN '15-30 days'
            ELSE 'Over 30 days'
        END AS delay_segment
    FROM delayed_orders
)
SELECT
    delay_segment,
    COUNT(*) AS late_orders,
    ROUND(AVG(delay_days), 2) AS average_delay_days,
    MAX(delay_days) AS maximum_delay_days
FROM segments
GROUP BY delay_segment
ORDER BY average_delay_days;


-- 6. Order fulfillment stage duration

SELECT
    COUNT(*) AS evaluated_orders,
    ROUND(AVG(TIMESTAMPDIFF(
        SECOND, order_purchase_timestamp,
        order_approved_at
    ) / 3600.0), 2) AS average_approval_hours,
    ROUND(AVG(TIMESTAMPDIFF(
        SECOND, order_approved_at,
        order_delivered_carrier_date
    ) / 86400.0), 2) AS average_preparation_days,
    ROUND(AVG(TIMESTAMPDIFF(
        SECOND, order_delivered_carrier_date,
        order_delivered_customer_date
    ) / 86400.0), 2) AS average_transit_days
FROM orders
WHERE order_status = 'delivered'
    AND order_approved_at >= order_purchase_timestamp
    AND order_delivered_carrier_date >= order_approved_at
    AND order_delivered_customer_date
        >= order_delivered_carrier_date;


-- 7. Freight analysis by customer state

SELECT
    c.customer_state,
    COUNT(*) AS items_sold,
    SUM(i.price) AS merchandise_value,
    SUM(i.freight_value) AS total_freight_value,
    ROUND(AVG(i.freight_value), 2) AS average_item_freight,
    ROUND(SUM(i.freight_value) * 100.0 /
        NULLIF(SUM(i.price + i.freight_value), 0), 2)
        AS freight_percentage
FROM order_items i
JOIN orders o ON i.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_state
ORDER BY freight_percentage DESC;


-- 8. Same-state vs interstate delivery

WITH order_routes AS (
    SELECT
        o.order_id,
        CASE
            WHEN SUM(CASE
                WHEN s.seller_state <> c.customer_state
                THEN 1 ELSE 0 END) = 0
            THEN 'Same State'
            WHEN SUM(CASE
                WHEN s.seller_state = c.customer_state
                THEN 1 ELSE 0 END) = 0
            THEN 'Interstate'
            ELSE 'Mixed'
        END AS route_type,
        SUM(i.freight_value) AS freight_value
    FROM orders o
    JOIN order_items i ON o.order_id = i.order_id
    JOIN sellers s ON i.seller_id = s.seller_id
    JOIN customers c ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY o.order_id
)
SELECT
    r.route_type,
    COUNT(*) AS evaluated_orders,
    ROUND(AVG(r.freight_value), 2)
        AS average_order_freight,
    ROUND(AVG(TIMESTAMPDIFF(
        SECOND, o.order_purchase_timestamp,
        o.order_delivered_customer_date
    ) / 86400.0), 2) AS average_delivery_days,
    ROUND(AVG(CASE
        WHEN DATE(o.order_delivered_customer_date)
        > DATE(o.order_estimated_delivery_date)
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS late_delivery_rate
FROM order_routes r
JOIN orders o ON r.order_id = o.order_id
WHERE o.order_delivered_customer_date IS NOT NULL
    AND o.order_estimated_delivery_date IS NOT NULL
    AND o.order_delivered_customer_date
        >= o.order_purchase_timestamp
GROUP BY r.route_type;


-- 9. Category delivery performance

WITH order_categories AS (
    SELECT DISTINCT
        i.order_id,
        cat.product_category_name_english AS category
    FROM order_items i
    JOIN products p ON i.product_id = p.product_id
    JOIN categories cat ON p.product_category_name =
        cat.product_category_name
)
SELECT
    oc.category,
    COUNT(*) AS evaluated_orders,
    ROUND(AVG(TIMESTAMPDIFF(
        SECOND, o.order_purchase_timestamp,
        o.order_delivered_customer_date
    ) / 86400.0), 2) AS average_delivery_days,
    ROUND(AVG(CASE
        WHEN DATE(o.order_delivered_customer_date)
        > DATE(o.order_estimated_delivery_date)
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS late_delivery_rate
FROM order_categories oc
JOIN orders o ON oc.order_id = o.order_id
WHERE o.order_status = 'delivered'
    AND o.order_delivered_customer_date IS NOT NULL
    AND o.order_estimated_delivery_date IS NOT NULL
    AND o.order_delivered_customer_date
        >= o.order_purchase_timestamp
GROUP BY oc.category
ORDER BY late_delivery_rate DESC;


-- 10. Regional logistics risk assessment

WITH regional_metrics AS (
    SELECT
        c.customer_state,
        COUNT(*) AS evaluated_orders,
        AVG(CASE
            WHEN DATE(o.order_delivered_customer_date)
            > DATE(o.order_estimated_delivery_date)
            THEN 1.0 ELSE 0.0 END) * 100
            AS late_delivery_rate,
        AVG(TIMESTAMPDIFF(
            SECOND, o.order_purchase_timestamp,
            o.order_delivered_customer_date
        ) / 86400.0) AS average_delivery_days
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
        AND o.order_delivered_customer_date IS NOT NULL
        AND o.order_estimated_delivery_date IS NOT NULL
        AND o.order_delivered_customer_date
            >= o.order_purchase_timestamp
    GROUP BY c.customer_state
)
SELECT
    customer_state,
    evaluated_orders,
    ROUND(late_delivery_rate, 2) AS late_delivery_rate,
    ROUND(average_delivery_days, 2) AS average_delivery_days,
    CASE
        WHEN evaluated_orders < 100
            THEN 'Insufficient Volume'
        WHEN late_delivery_rate > 15
            THEN 'High Risk'
        WHEN late_delivery_rate > 10
            THEN 'Moderate Risk'
        ELSE 'Standard'
    END AS logistics_risk
FROM regional_metrics
ORDER BY late_delivery_rate DESC;
