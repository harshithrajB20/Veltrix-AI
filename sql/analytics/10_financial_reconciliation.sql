
-- VELTRIX AI
-- Module 10: Financial Reconciliation

USE veltrix_ai;

-- 1. Marketplace financial overview

SELECT
    (SELECT SUM(price) FROM order_items)
        AS total_merchandise_value,
    (SELECT SUM(freight_value) FROM order_items)
        AS total_freight_value,
    (SELECT SUM(price + freight_value)
        FROM order_items) AS expected_item_value,
    (SELECT SUM(payment_value) FROM payments)
        AS total_recorded_payments,
    (SELECT SUM(payment_value) FROM payments)
        - (SELECT SUM(price + freight_value)
            FROM order_items) AS net_difference;


-- 2. Order-level financial reconciliation

WITH item_values AS (
    SELECT
        order_id,
        COUNT(*) AS item_count,
        SUM(price) AS merchandise_value,
        SUM(freight_value) AS freight_value
    FROM order_items
    GROUP BY order_id
),
payment_values AS (
    SELECT
        order_id,
        COUNT(*) AS payment_count,
        SUM(payment_value) AS recorded_payment
    FROM payments
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.order_status,
    o.order_purchase_timestamp,
    COALESCE(i.item_count, 0) AS item_count,
    COALESCE(p.payment_count, 0) AS payment_count,
    COALESCE(i.merchandise_value, 0)
        AS merchandise_value,
    COALESCE(i.freight_value, 0) AS freight_value,
    COALESCE(i.merchandise_value, 0)
        + COALESCE(i.freight_value, 0)
        AS expected_value,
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
LEFT JOIN item_values i ON o.order_id = i.order_id
LEFT JOIN payment_values p ON o.order_id = p.order_id
ORDER BY o.order_id;


-- 3. Financial reconciliation summary

WITH items AS (
    SELECT order_id,
        SUM(price + freight_value) AS expected_value
    FROM order_items
    GROUP BY order_id
),
paid AS (
    SELECT order_id,
        SUM(payment_value) AS recorded_payment
    FROM payments
    GROUP BY order_id
),
reconciliation AS (
    SELECT
        COALESCE(i.expected_value, 0) AS expected_value,
        COALESCE(p.recorded_payment, 0)
            AS recorded_payment,
        COALESCE(p.recorded_payment, 0)
            - COALESCE(i.expected_value, 0)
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
                p.recorded_payment - i.expected_value
            ) <= 0.01
                THEN 'Reconciled'
            WHEN p.recorded_payment > i.expected_value
                THEN 'Payment Above Item Value'
            ELSE 'Payment Below Item Value'
        END AS reconciliation_status
    FROM orders o
    LEFT JOIN items i ON o.order_id = i.order_id
    LEFT JOIN paid p ON o.order_id = p.order_id
)
SELECT
    reconciliation_status,
    COUNT(*) AS total_orders,
    SUM(expected_value) AS expected_value,
    SUM(recorded_payment) AS recorded_payment,
    SUM(payment_difference) AS net_difference,
    SUM(ABS(payment_difference)) AS absolute_difference
FROM reconciliation
GROUP BY reconciliation_status
ORDER BY total_orders DESC;


-- 4. Financial reconciliation by order status

WITH items AS (
    SELECT order_id,
        SUM(price + freight_value) AS expected_value
    FROM order_items
    GROUP BY order_id
),
paid AS (
    SELECT order_id,
        SUM(payment_value) AS recorded_payment
    FROM payments
    GROUP BY order_id
)
SELECT
    o.order_status,
    COUNT(*) AS total_orders,
    SUM(COALESCE(i.expected_value, 0))
        AS expected_value,
    SUM(COALESCE(p.recorded_payment, 0))
        AS recorded_payment,
    SUM(COALESCE(p.recorded_payment, 0)
        - COALESCE(i.expected_value, 0))
        AS net_difference
FROM orders o
LEFT JOIN items i ON o.order_id = i.order_id
LEFT JOIN paid p ON o.order_id = p.order_id
GROUP BY o.order_status
ORDER BY total_orders DESC;


-- 5. Monthly financial reconciliation

WITH items AS (
    SELECT order_id,
        SUM(price + freight_value) AS expected_value
    FROM order_items
    GROUP BY order_id
),
paid AS (
    SELECT order_id,
        SUM(payment_value) AS recorded_payment
    FROM payments
    GROUP BY order_id
)
SELECT
    DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m')
        AS sales_month,
    COUNT(*) AS total_orders,
    SUM(COALESCE(i.expected_value, 0))
        AS expected_value,
    SUM(COALESCE(p.recorded_payment, 0))
        AS recorded_payment,
    SUM(COALESCE(p.recorded_payment, 0)
        - COALESCE(i.expected_value, 0))
        AS net_difference
FROM orders o
LEFT JOIN items i ON o.order_id = i.order_id
LEFT JOIN paid p ON o.order_id = p.order_id
GROUP BY sales_month
ORDER BY sales_month;


-- 6. Missing financial records

WITH items AS (
    SELECT order_id, COUNT(*) AS item_count
    FROM order_items
    GROUP BY order_id
),
paid AS (
    SELECT order_id,
        COUNT(*) AS payment_count,
        SUM(payment_value) AS recorded_payment
    FROM payments
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.order_status,
    COALESCE(i.item_count, 0) AS item_count,
    COALESCE(p.payment_count, 0) AS payment_count,
    COALESCE(p.recorded_payment, 0)
        AS recorded_payment,
    CASE
        WHEN i.order_id IS NULL
            AND p.order_id IS NULL
            THEN 'Missing Both Records'
        WHEN i.order_id IS NULL
            THEN 'Missing Item Records'
        ELSE 'Missing Payment Records'
    END AS issue_type
FROM orders o
LEFT JOIN items i ON o.order_id = i.order_id
LEFT JOIN paid p ON o.order_id = p.order_id
WHERE i.order_id IS NULL OR p.order_id IS NULL
ORDER BY recorded_payment DESC;


-- 7. Largest 100 financial discrepancies

WITH items AS (
    SELECT order_id,
        SUM(price + freight_value) AS expected_value
    FROM order_items
    GROUP BY order_id
),
paid AS (
    SELECT order_id,
        SUM(payment_value) AS recorded_payment
    FROM payments
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.order_status,
    i.expected_value,
    p.recorded_payment,
    p.recorded_payment - i.expected_value
        AS payment_difference,
    ABS(p.recorded_payment - i.expected_value)
        AS absolute_difference
FROM orders o
JOIN items i ON o.order_id = i.order_id
JOIN paid p ON o.order_id = p.order_id
WHERE ABS(p.recorded_payment - i.expected_value) > 0.01
ORDER BY absolute_difference DESC, o.order_id
LIMIT 100;


-- 8. Payment data quality exceptions

SELECT
    order_id,
    payment_sequential,
    payment_type,
    payment_installments,
    payment_value,
    CASE
        WHEN payment_value < 0
            THEN 'Negative Payment'
        WHEN payment_type = 'not_defined'
            THEN 'Undefined Payment Method'
        WHEN payment_installments < 0
            THEN 'Negative Installments'
        WHEN payment_type = 'credit_card'
            AND payment_installments = 0
            THEN 'Zero Credit Card Installments'
        WHEN payment_value = 0
            THEN 'Zero Payment Value'
        ELSE 'Other'
    END AS quality_flag
FROM payments
WHERE payment_value <= 0
    OR payment_type = 'not_defined'
    OR payment_installments < 0
    OR (
        payment_type = 'credit_card'
        AND payment_installments = 0
    )
ORDER BY order_id, payment_sequential;


-- 9. Payments associated with non-delivered orders

SELECT
    o.order_status,
    COUNT(DISTINCT o.order_id) AS associated_orders,
    COUNT(*) AS total_payment_transactions,
    SUM(p.payment_value) AS recorded_payment_value
FROM orders o
JOIN payments p ON o.order_id = p.order_id
WHERE o.order_status <> 'delivered'
GROUP BY o.order_status
ORDER BY recorded_payment_value DESC;


-- 10. Financial discrepancy review priorities

WITH items AS (
    SELECT order_id,
        SUM(price + freight_value) AS expected_value
    FROM order_items
    GROUP BY order_id
),
paid AS (
    SELECT order_id,
        SUM(payment_value) AS recorded_payment
    FROM payments
    GROUP BY order_id
),
classified AS (
    SELECT
        o.order_id,
        COALESCE(p.recorded_payment, 0)
            - COALESCE(i.expected_value, 0)
            AS payment_difference,
        CASE
            WHEN i.order_id IS NULL
                OR p.order_id IS NULL
                THEN 'Missing Records Review'
            WHEN ABS(
                p.recorded_payment - i.expected_value
            ) <= 0.01
                THEN 'Reconciled'
            WHEN ABS(
                p.recorded_payment - i.expected_value
            ) >= 100
                THEN 'High Priority Review'
            WHEN ABS(
                p.recorded_payment - i.expected_value
            ) >= 10
                THEN 'Medium Priority Review'
            ELSE 'Low Priority Review'
        END AS review_priority
    FROM orders o
    LEFT JOIN items i ON o.order_id = i.order_id
    LEFT JOIN paid p ON o.order_id = p.order_id
)
SELECT
    review_priority,
    COUNT(*) AS total_orders,
    SUM(payment_difference) AS net_difference,
    SUM(ABS(payment_difference))
        AS absolute_difference
FROM classified
GROUP BY review_priority
ORDER BY absolute_difference DESC;
