
-- =====================================================
-- VELTRIX AI
-- Module 01: Executive Business KPI Analysis
-- Database: MySQL 8.0
-- =====================================================

USE veltrix_ai;

-- =====================================================
-- 1. Business Overview
-- =====================================================

SELECT
    (SELECT COUNT(*) FROM orders)
        AS total_orders,

    (SELECT COUNT(DISTINCT customer_unique_id)
     FROM customers)
        AS unique_customers,

    (SELECT COUNT(*) FROM products)
        AS total_products,

    (SELECT COUNT(*) FROM sellers)
        AS total_sellers,

    (SELECT COUNT(*) FROM categories)
        AS total_categories,

    (SELECT COUNT(*) FROM order_items)
        AS total_order_items;


-- =====================================================
-- 2. Financial Performance
-- Currency: Brazilian Real (BRL)
-- =====================================================

SELECT
    SUM(price) AS total_merchandise_value,

    SUM(freight_value) AS total_freight_value,

    SUM(price + freight_value)
        AS total_order_item_value,

    ROUND(AVG(price), 2)
        AS average_item_price,

    ROUND(AVG(freight_value), 2)
        AS average_item_freight,

    ROUND(
        SUM(freight_value) * 100.0 /
        NULLIF(SUM(price + freight_value), 0),
        2
    ) AS freight_percentage

FROM order_items;


-- =====================================================
-- 3. Payment Performance
-- =====================================================

SELECT
    COUNT(*) AS total_payment_transactions,

    COUNT(DISTINCT order_id)
        AS orders_with_payments,

    SUM(payment_value)
        AS total_recorded_payments,

    ROUND(
        SUM(payment_value) /
        NULLIF(COUNT(DISTINCT order_id), 0),
        2
    ) AS average_payment_per_paid_order

FROM payments;


-- =====================================================
-- 4. Order Status Distribution
-- =====================================================

SELECT
    order_status,

    COUNT(*) AS total_orders,

    ROUND(
        COUNT(*) * 100.0 /
        (SELECT COUNT(*) FROM orders),
        2
    ) AS percentage

FROM orders

GROUP BY order_status

ORDER BY total_orders DESC;


-- =====================================================
-- 5. Order Fulfilment KPIs
-- =====================================================

SELECT
    COUNT(*) AS total_orders,

    SUM(
        CASE WHEN order_status = 'delivered'
        THEN 1 ELSE 0 END
    ) AS delivered_orders,

    SUM(
        CASE WHEN order_status = 'canceled'
        THEN 1 ELSE 0 END
    ) AS canceled_orders,

    SUM(
        CASE WHEN order_status = 'unavailable'
        THEN 1 ELSE 0 END
    ) AS unavailable_orders,

    ROUND(
        AVG(
            CASE WHEN order_status = 'delivered'
            THEN 1.0 ELSE 0.0 END
        ) * 100,
        2
    ) AS delivery_rate,

    ROUND(
        AVG(
            CASE WHEN order_status = 'canceled'
            THEN 1.0 ELSE 0.0 END
        ) * 100,
        2
    ) AS cancellation_rate

FROM orders;


-- =====================================================
-- 6. Delivery Performance
-- =====================================================

SELECT
    COUNT(*) AS evaluated_deliveries,

    ROUND(
        AVG(
            TIMESTAMPDIFF(
                HOUR,
                order_purchase_timestamp,
                order_delivered_customer_date
            ) / 24.0
        ),
        2
    ) AS average_delivery_days,

    SUM(
        CASE
            WHEN DATE(order_delivered_customer_date)
                 <= DATE(order_estimated_delivery_date)
            THEN 1 ELSE 0
        END
    ) AS on_time_deliveries,

    SUM(
        CASE
            WHEN DATE(order_delivered_customer_date)
                 > DATE(order_estimated_delivery_date)
            THEN 1 ELSE 0
        END
    ) AS late_deliveries,

    ROUND(
        AVG(
            CASE
                WHEN DATE(order_delivered_customer_date)
                     <= DATE(order_estimated_delivery_date)
                THEN 1.0 ELSE 0.0
            END
        ) * 100,
        2
    ) AS on_time_delivery_rate

FROM orders

WHERE order_status = 'delivered'
    AND order_delivered_customer_date IS NOT NULL
    AND order_estimated_delivery_date IS NOT NULL
    AND order_delivered_customer_date
        >= order_purchase_timestamp;


-- =====================================================
-- 7. Customer Satisfaction KPIs
-- =====================================================

SELECT
    COUNT(*) AS total_reviews,

    ROUND(AVG(review_score), 2)
        AS average_review_score,

    SUM(
        CASE WHEN review_score >= 4
        THEN 1 ELSE 0 END
    ) AS positive_reviews,

    SUM(
        CASE WHEN review_score <= 2
        THEN 1 ELSE 0 END
    ) AS negative_reviews,

    ROUND(
        AVG(
            CASE WHEN review_score >= 4
            THEN 1.0 ELSE 0.0 END
        ) * 100,
        2
    ) AS positive_review_rate,

    ROUND(
        AVG(
            CASE WHEN review_score <= 2
            THEN 1.0 ELSE 0.0 END
        ) * 100,
        2
    ) AS negative_review_rate

FROM reviews;


-- =====================================================
-- 8. Dataset Coverage Period
-- =====================================================

SELECT
    MIN(order_purchase_timestamp)
        AS first_order_date,

    MAX(order_purchase_timestamp)
        AS last_order_date,

    DATEDIFF(
        MAX(order_purchase_timestamp),
        MIN(order_purchase_timestamp)
    ) + 1 AS total_days_covered

FROM orders;
