
-- VELTRIX AI
-- Module 09: Payment Behaviour Analytics
-- Scope: Recorded payments across all order statuses

USE veltrix_ai;

-- 1. Payment overview

SELECT
    COUNT(*) AS total_payment_transactions,
    COUNT(DISTINCT order_id) AS paid_orders,
    SUM(payment_value) AS total_payment_value,
    ROUND(AVG(payment_value), 2)
        AS average_transaction_value,
    ROUND(SUM(payment_value) /
        NULLIF(COUNT(DISTINCT order_id), 0), 2)
        AS average_order_payment
FROM payments;


-- 2. Payment method distribution

SELECT
    payment_type,
    COUNT(*) AS total_transactions,
    COUNT(DISTINCT order_id) AS associated_orders,
    SUM(payment_value) AS total_payment_value,
    ROUND(AVG(payment_value), 2)
        AS average_transaction_value,
    ROUND(COUNT(*) * 100.0 /
        (SELECT COUNT(*) FROM payments), 2)
        AS transaction_share
FROM payments
GROUP BY payment_type
ORDER BY total_payment_value DESC;


-- 3. Payment method value contribution

WITH method_values AS (
    SELECT
        payment_type,
        SUM(payment_value) AS payment_value
    FROM payments
    GROUP BY payment_type
)
SELECT
    payment_type,
    payment_value,
    ROUND(payment_value * 100.0 /
        NULLIF(SUM(payment_value) OVER (), 0), 2)
        AS payment_value_share
FROM method_values
ORDER BY payment_value DESC;


-- 4. Credit card installment distribution

SELECT
    payment_installments,
    COUNT(*) AS total_transactions,
    COUNT(DISTINCT order_id) AS associated_orders,
    SUM(payment_value) AS total_payment_value,
    ROUND(AVG(payment_value), 2)
        AS average_transaction_value
FROM payments
WHERE payment_type = 'credit_card'
GROUP BY payment_installments
ORDER BY payment_installments;


-- 5. Credit card installment segmentation

WITH segments AS (
    SELECT
        payment_value,
        CASE
            WHEN payment_installments <= 0
                THEN 'Invalid or Zero Installments'
            WHEN payment_installments = 1
                THEN 'Single Payment'
            WHEN payment_installments <= 3
                THEN '2-3 Installments'
            WHEN payment_installments <= 6
                THEN '4-6 Installments'
            WHEN payment_installments <= 12
                THEN '7-12 Installments'
            ELSE 'Over 12 Installments'
        END AS installment_segment
    FROM payments
    WHERE payment_type = 'credit_card'
)
SELECT
    installment_segment,
    COUNT(*) AS total_transactions,
    SUM(payment_value) AS total_payment_value,
    ROUND(AVG(payment_value), 2)
        AS average_transaction_value
FROM segments
GROUP BY installment_segment
ORDER BY total_payment_value DESC;


-- 6. Multiple payment methods

WITH order_payments AS (
    SELECT
        order_id,
        COUNT(*) AS transaction_count,
        COUNT(DISTINCT payment_type) AS method_count,
        SUM(payment_value) AS total_payment_value
    FROM payments
    GROUP BY order_id
),
segments AS (
    SELECT *,
        CASE
            WHEN transaction_count = 1
                THEN 'Single Transaction'
            WHEN method_count = 1
                THEN 'Multiple Transactions Same Method'
            ELSE 'Multiple Payment Methods'
        END AS payment_segment
    FROM order_payments
)
SELECT
    payment_segment,
    COUNT(*) AS total_orders,
    SUM(total_payment_value) AS total_payment_value,
    ROUND(AVG(total_payment_value), 2)
        AS average_order_payment
FROM segments
GROUP BY payment_segment
ORDER BY total_orders DESC;


-- 7. Monthly payment trends

SELECT
    DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m')
        AS sales_month,
    p.payment_type,
    COUNT(*) AS total_transactions,
    SUM(p.payment_value) AS total_payment_value
FROM payments p
JOIN orders o ON p.order_id = o.order_id
GROUP BY sales_month, p.payment_type
ORDER BY sales_month, p.payment_type;


-- 8. Regional payment preferences

SELECT
    c.customer_state,
    p.payment_type,
    COUNT(*) AS total_transactions,
    SUM(p.payment_value) AS total_payment_value,
    ROUND(
        COUNT(*) * 100.0 /
        NULLIF(SUM(COUNT(*)) OVER (
            PARTITION BY c.customer_state
        ), 0), 2
    ) AS regional_transaction_share
FROM payments p
JOIN orders o ON p.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.customer_state, p.payment_type
ORDER BY c.customer_state, total_transactions DESC;


-- 9. Payment method vs order status

SELECT
    p.payment_type,
    o.order_status,
    COUNT(*) AS total_transactions,
    COUNT(DISTINCT o.order_id) AS associated_orders,
    SUM(p.payment_value) AS total_payment_value
FROM payments p
JOIN orders o ON p.order_id = o.order_id
GROUP BY p.payment_type, o.order_status
ORDER BY p.payment_type, total_transactions DESC;


-- 10. Order payment value segmentation

WITH order_payments AS (
    SELECT
        order_id,
        SUM(payment_value) AS total_payment_value
    FROM payments
    GROUP BY order_id
),
segments AS (
    SELECT *,
        CASE
            WHEN total_payment_value < 100
                THEN 'Below 100'
            WHEN total_payment_value < 300
                THEN '100-299.99'
            WHEN total_payment_value < 1000
                THEN '300-999.99'
            ELSE '1000 and Above'
        END AS payment_value_segment
    FROM order_payments
)
SELECT
    payment_value_segment,
    COUNT(*) AS total_orders,
    SUM(total_payment_value) AS total_payment_value,
    ROUND(AVG(total_payment_value), 2)
        AS average_order_payment
FROM segments
GROUP BY payment_value_segment
ORDER BY average_order_payment;
