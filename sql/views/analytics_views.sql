
-- VELTRIX AI
-- Reusable Business Analytics Views

USE veltrix_ai;

-- 1. Order-level financial intelligence

CREATE OR REPLACE VIEW vw_order_financials AS
SELECT
    o.order_id,
    o.order_status,
    o.order_purchase_timestamp,
    COALESCE(i.item_count, 0) AS item_count,
    COALESCE(i.merchandise_value, 0)
        AS merchandise_value,
    COALESCE(i.freight_value, 0)
        AS freight_value,
    COALESCE(i.merchandise_value, 0)
        + COALESCE(i.freight_value, 0)
        AS expected_value,
    COALESCE(p.payment_count, 0)
        AS payment_count,
    COALESCE(p.recorded_payment, 0)
        AS recorded_payment,
    COALESCE(p.recorded_payment, 0)
        - COALESCE(i.merchandise_value, 0)
        - COALESCE(i.freight_value, 0)
        AS payment_difference,
    CASE
        WHEN i.order_id IS NULL
            AND p.order_id IS NULL
            THEN 'Missing Both Records'
        WHEN i.order_id IS NULL
            THEN 'Missing Item Records'
        WHEN p.order_id IS NULL
            THEN 'Missing Payment Records'
        WHEN ABS(
            p.recorded_payment
            - i.merchandise_value
            - i.freight_value
        ) <= 0.01
            THEN 'Reconciled'
        WHEN p.recorded_payment >
            i.merchandise_value + i.freight_value
            THEN 'Payment Above Item Value'
        ELSE 'Payment Below Item Value'
    END AS reconciliation_status
FROM orders o
LEFT JOIN (
    SELECT
        order_id,
        COUNT(*) AS item_count,
        SUM(price) AS merchandise_value,
        SUM(freight_value) AS freight_value
    FROM order_items
    GROUP BY order_id
) i ON o.order_id = i.order_id
LEFT JOIN (
    SELECT
        order_id,
        COUNT(*) AS payment_count,
        SUM(payment_value) AS recorded_payment
    FROM payments
    GROUP BY order_id
) p ON o.order_id = p.order_id;


-- 2. Central order analytics dataset

CREATE OR REPLACE VIEW vw_order_analytics AS
SELECT
    o.order_id,
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,
    o.order_status,
    o.order_purchase_timestamp,
    o.order_approved_at,
    o.order_delivered_carrier_date,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    DATE(o.order_purchase_timestamp)
        AS purchase_date,
    YEAR(o.order_purchase_timestamp)
        AS purchase_year,
    MONTH(o.order_purchase_timestamp)
        AS purchase_month,
    f.item_count,
    f.merchandise_value,
    f.freight_value,
    f.expected_value,
    f.recorded_payment,
    f.payment_difference,
    f.reconciliation_status,
    r.review_count,
    ROUND(r.average_review_score, 2)
        AS average_review_score,
    CASE
        WHEN o.order_status = 'delivered'
            AND o.order_delivered_customer_date
                >= o.order_purchase_timestamp
        THEN ROUND(TIMESTAMPDIFF(
            SECOND,
            o.order_purchase_timestamp,
            o.order_delivered_customer_date
        ) / 86400.0, 2)
        ELSE NULL
    END AS delivery_days,
    CASE
        WHEN o.order_status = 'delivered'
            AND o.order_delivered_customer_date
                >= o.order_purchase_timestamp
            AND o.order_estimated_delivery_date
                IS NOT NULL
        THEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_estimated_delivery_date
        )
        ELSE NULL
    END AS delivery_delay_days,
    CASE
        WHEN o.order_status <> 'delivered'
            THEN 'Not Delivered'
        WHEN o.order_delivered_customer_date IS NULL
            OR o.order_estimated_delivery_date IS NULL
            OR o.order_delivered_customer_date
                < o.order_purchase_timestamp
            THEN 'Unknown'
        WHEN DATE(o.order_delivered_customer_date)
            > DATE(o.order_estimated_delivery_date)
            THEN 'Late'
        ELSE 'On Time'
    END AS delivery_status
FROM orders o
JOIN customers c
    ON o.customer_id = c.customer_id
JOIN vw_order_financials f
    ON o.order_id = f.order_id
LEFT JOIN (
    SELECT
        order_id,
        COUNT(*) AS review_count,
        AVG(review_score) AS average_review_score
    FROM reviews
    GROUP BY order_id
) r ON o.order_id = r.order_id;


-- 3. Monthly business performance

CREATE OR REPLACE VIEW vw_monthly_business AS
SELECT
    CAST(DATE_FORMAT(
        order_purchase_timestamp, '%Y-%m-01'
    ) AS DATE) AS sales_month,
    COUNT(*) AS delivered_orders,
    COUNT(DISTINCT customer_unique_id)
        AS unique_customers,
    SUM(item_count) AS items_sold,
    SUM(merchandise_value) AS merchandise_value,
    SUM(freight_value) AS freight_value,
    SUM(recorded_payment) AS recorded_payments,
    ROUND(AVG(merchandise_value), 2)
        AS average_order_value,
    ROUND(AVG(delivery_days), 2)
        AS average_delivery_days,
    ROUND(AVG(average_review_score), 2)
        AS average_review_score,
    SUM(CASE WHEN delivery_status = 'Late'
        THEN 1 ELSE 0 END) AS late_orders,
    ROUND(
        SUM(CASE WHEN delivery_status = 'On Time'
            THEN 1 ELSE 0 END) * 100.0 /
        NULLIF(SUM(CASE
            WHEN delivery_status IN ('On Time', 'Late')
            THEN 1 ELSE 0 END), 0), 2
    ) AS on_time_delivery_rate
FROM vw_order_analytics
WHERE order_status = 'delivered'
GROUP BY sales_month;


-- 4. Customer RFM dataset
-- Recency is measured relative to the dataset,
-- not the current calendar date.

CREATE OR REPLACE VIEW vw_customer_rfm AS
SELECT
    a.customer_unique_id,
    ref.analysis_date,
    MIN(a.order_purchase_timestamp)
        AS first_purchase,
    MAX(a.order_purchase_timestamp)
        AS last_purchase,
    DATEDIFF(
        ref.analysis_date,
        MAX(a.order_purchase_timestamp)
    ) AS recency,
    COUNT(*) AS frequency,
    SUM(a.merchandise_value) AS monetary,
    ROUND(AVG(a.merchandise_value), 2)
        AS average_order_value
FROM vw_order_analytics a
CROSS JOIN (
    SELECT DATE_ADD(
        DATE(MAX(order_purchase_timestamp)),
        INTERVAL 1 DAY
    ) AS analysis_date
    FROM orders
    WHERE order_status = 'delivered'
) ref
WHERE a.order_status = 'delivered'
GROUP BY a.customer_unique_id, ref.analysis_date;


-- 5. Product performance

CREATE OR REPLACE VIEW vw_product_performance AS
SELECT
    p.product_id,
    cat.product_category_name_english AS category,
    COUNT(i.order_id) AS items_sold,
    COUNT(DISTINCT i.order_id) AS delivered_orders,
    COUNT(DISTINCT i.seller_id) AS active_sellers,
    COALESCE(SUM(i.price), 0) AS merchandise_value,
    COALESCE(SUM(i.freight_value), 0) AS freight_value,
    ROUND(AVG(i.price), 2) AS average_item_price
FROM products p
JOIN categories cat
    ON p.product_category_name =
        cat.product_category_name
LEFT JOIN (
    order_items i
    INNER JOIN orders o
        ON i.order_id = o.order_id
        AND o.order_status = 'delivered'
) ON p.product_id = i.product_id
GROUP BY
    p.product_id,
    cat.product_category_name_english;


-- 6. Seller performance

CREATE OR REPLACE VIEW vw_seller_performance AS
SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,
    COUNT(DISTINCT i.order_id) AS delivered_orders,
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
) ON s.seller_id = i.seller_id
GROUP BY
    s.seller_id,
    s.seller_city,
    s.seller_state;


-- 7. Delivery analytics

CREATE OR REPLACE VIEW vw_delivery_analytics AS
SELECT
    order_id,
    customer_state,
    customer_city,
    order_purchase_timestamp,
    order_delivered_customer_date,
    order_estimated_delivery_date,
    delivery_days,
    delivery_delay_days,
    delivery_status,
    merchandise_value,
    freight_value,
    average_review_score,
    CASE
        WHEN delivery_delay_days <= 0
            THEN 'On Time'
        WHEN delivery_delay_days <= 3
            THEN '1-3 Days Late'
        WHEN delivery_delay_days <= 7
            THEN '4-7 Days Late'
        WHEN delivery_delay_days <= 14
            THEN '8-14 Days Late'
        ELSE 'Over 14 Days Late'
    END AS delay_segment
FROM vw_order_analytics
WHERE order_status = 'delivered'
    AND delivery_status IN ('On Time', 'Late');


-- 8. Regional performance

CREATE OR REPLACE VIEW vw_regional_performance AS
SELECT
    customer_state,
    COUNT(*) AS delivered_orders,
    COUNT(DISTINCT customer_unique_id)
        AS unique_customers,
    SUM(item_count) AS items_sold,
    SUM(merchandise_value) AS merchandise_value,
    SUM(freight_value) AS freight_value,
    ROUND(AVG(merchandise_value), 2)
        AS average_order_value,
    ROUND(AVG(delivery_days), 2)
        AS average_delivery_days,
    ROUND(AVG(average_review_score), 2)
        AS average_review_score,
    ROUND(
        SUM(CASE WHEN delivery_status = 'On Time'
            THEN 1 ELSE 0 END) * 100.0 /
        NULLIF(SUM(CASE
            WHEN delivery_status IN ('On Time', 'Late')
            THEN 1 ELSE 0 END), 0), 2
    ) AS on_time_delivery_rate
FROM vw_order_analytics
WHERE order_status = 'delivered'
GROUP BY customer_state;
