
-- VELTRIX AI
-- Module 07: Customer Satisfaction Analytics

USE veltrix_ai;

-- 1. Review overview

SELECT
    COUNT(*) AS total_reviews,
    COUNT(DISTINCT order_id) AS reviewed_orders,
    ROUND(AVG(review_score), 2) AS average_review_score,
    SUM(CASE WHEN review_score >= 4
        THEN 1 ELSE 0 END) AS positive_reviews,
    SUM(CASE WHEN review_score = 3
        THEN 1 ELSE 0 END) AS neutral_reviews,
    SUM(CASE WHEN review_score <= 2
        THEN 1 ELSE 0 END) AS negative_reviews,
    ROUND(AVG(CASE WHEN review_score >= 4
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS positive_review_rate
FROM reviews;


-- 2. Review score distribution

SELECT
    review_score,
    COUNT(*) AS total_reviews,
    ROUND(COUNT(*) * 100.0 /
        (SELECT COUNT(*) FROM reviews), 2)
        AS review_percentage
FROM reviews
GROUP BY review_score
ORDER BY review_score;


-- 3. Monthly customer satisfaction

SELECT
    DATE_FORMAT(review_creation_date, '%Y-%m')
        AS review_month,
    COUNT(*) AS total_reviews,
    ROUND(AVG(review_score), 2) AS average_review_score,
    ROUND(AVG(CASE WHEN review_score <= 2
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS negative_review_rate
FROM reviews
GROUP BY review_month
ORDER BY review_month;


-- 4. Delivery punctuality vs satisfaction

WITH order_reviews AS (
    SELECT order_id, AVG(review_score) AS review_score
    FROM reviews
    GROUP BY order_id
)
SELECT
    CASE
        WHEN DATE(o.order_delivered_customer_date)
            <= DATE(o.order_estimated_delivery_date)
        THEN 'On Time'
        ELSE 'Late'
    END AS delivery_status,
    COUNT(*) AS reviewed_orders,
    ROUND(AVG(r.review_score), 2) AS average_review_score,
    ROUND(AVG(CASE WHEN r.review_score <= 2
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS negative_review_rate
FROM orders o
JOIN order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered'
    AND o.order_delivered_customer_date IS NOT NULL
    AND o.order_estimated_delivery_date IS NOT NULL
    AND o.order_delivered_customer_date
        >= o.order_purchase_timestamp
GROUP BY delivery_status;


-- 5. Delay severity vs satisfaction

WITH order_reviews AS (
    SELECT order_id, AVG(review_score) AS review_score
    FROM reviews
    GROUP BY order_id
),
delay_data AS (
    SELECT
        r.review_score,
        DATEDIFF(
            o.order_delivered_customer_date,
            o.order_estimated_delivery_date
        ) AS delay_days
    FROM orders o
    JOIN order_reviews r ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
        AND o.order_delivered_customer_date IS NOT NULL
        AND o.order_estimated_delivery_date IS NOT NULL
        AND o.order_delivered_customer_date
            >= o.order_purchase_timestamp
),
segments AS (
    SELECT *,
        CASE
            WHEN delay_days <= 0 THEN 'On Time'
            WHEN delay_days <= 3 THEN '1-3 days late'
            WHEN delay_days <= 7 THEN '4-7 days late'
            WHEN delay_days <= 14 THEN '8-14 days late'
            ELSE 'Over 14 days late'
        END AS delay_segment
    FROM delay_data
)
SELECT
    delay_segment,
    COUNT(*) AS reviewed_orders,
    ROUND(AVG(review_score), 2) AS average_review_score,
    ROUND(AVG(CASE WHEN review_score <= 2
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS negative_review_rate,
    ROUND(AVG(delay_days), 2) AS average_delay_days
FROM segments
GROUP BY delay_segment
ORDER BY average_delay_days;


-- 6. Order status vs customer satisfaction

WITH order_reviews AS (
    SELECT order_id, AVG(review_score) AS review_score
    FROM reviews
    GROUP BY order_id
)
SELECT
    o.order_status,
    COUNT(*) AS reviewed_orders,
    ROUND(AVG(r.review_score), 2) AS average_review_score,
    ROUND(AVG(CASE WHEN r.review_score <= 2
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS negative_review_rate
FROM orders o
JOIN order_reviews r ON o.order_id = r.order_id
GROUP BY o.order_status
ORDER BY reviewed_orders DESC;


-- 7. Freight burden vs satisfaction

WITH order_values AS (
    SELECT
        order_id,
        SUM(price) AS merchandise_value,
        SUM(freight_value) AS freight_value
    FROM order_items
    GROUP BY order_id
),
order_reviews AS (
    SELECT order_id, AVG(review_score) AS review_score
    FROM reviews
    GROUP BY order_id
),
segments AS (
    SELECT
        r.review_score,
        CASE
            WHEN v.freight_value /
                NULLIF(v.merchandise_value +
                v.freight_value, 0) <= 0.10
                THEN '0-10%'
            WHEN v.freight_value /
                NULLIF(v.merchandise_value +
                v.freight_value, 0) <= 0.20
                THEN '10-20%'
            WHEN v.freight_value /
                NULLIF(v.merchandise_value +
                v.freight_value, 0) <= 0.30
                THEN '20-30%'
            ELSE 'Over 30%'
        END AS freight_segment
    FROM orders o
    JOIN order_values v ON o.order_id = v.order_id
    JOIN order_reviews r ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
        AND v.merchandise_value + v.freight_value > 0
)
SELECT
    freight_segment,
    COUNT(*) AS reviewed_orders,
    ROUND(AVG(review_score), 2) AS average_review_score,
    ROUND(AVG(CASE WHEN review_score <= 2
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS negative_review_rate
FROM segments
GROUP BY freight_segment
ORDER BY freight_segment;


-- 8. Review comment participation

SELECT
    review_score,
    COUNT(*) AS total_reviews,
    SUM(CASE
        WHEN NULLIF(TRIM(review_comment_message), '')
            IS NOT NULL
        THEN 1 ELSE 0 END) AS reviews_with_comments,
    ROUND(AVG(CASE
        WHEN NULLIF(TRIM(review_comment_message), '')
            IS NOT NULL
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS comment_participation_rate
FROM reviews
GROUP BY review_score
ORDER BY review_score;


-- 9. Customer satisfaction by state

WITH order_reviews AS (
    SELECT order_id, AVG(review_score) AS review_score
    FROM reviews
    GROUP BY order_id
)
SELECT
    c.customer_state,
    COUNT(*) AS reviewed_orders,
    ROUND(AVG(r.review_score), 2) AS average_review_score,
    ROUND(AVG(CASE WHEN r.review_score <= 2
        THEN 1.0 ELSE 0.0 END) * 100, 2)
        AS negative_review_rate
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_state
ORDER BY negative_review_rate DESC;


-- 10. Negative review diagnostic dataset

WITH order_reviews AS (
    SELECT
        order_id,
        AVG(review_score) AS average_review_score,
        COUNT(*) AS review_count
    FROM reviews
    GROUP BY order_id
),
order_values AS (
    SELECT
        order_id,
        COUNT(*) AS items_count,
        SUM(price) AS merchandise_value,
        SUM(freight_value) AS freight_value
    FROM order_items
    GROUP BY order_id
)
SELECT
    o.order_id,
    c.customer_state,
    o.order_status,
    ROUND(r.average_review_score, 2)
        AS average_review_score,
    r.review_count,
    v.items_count,
    v.merchandise_value,
    v.freight_value,
    CASE
        WHEN o.order_delivered_customer_date
            >= o.order_purchase_timestamp
        THEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_estimated_delivery_date
        )
        ELSE NULL
    END AS delay_days,
    CASE
        WHEN o.order_status = 'canceled'
            THEN 'Canceled Order'
        WHEN o.order_status = 'unavailable'
            THEN 'Unavailable Order'
        WHEN o.order_delivered_customer_date
            >= o.order_purchase_timestamp
            AND DATE(o.order_delivered_customer_date)
            > DATE(o.order_estimated_delivery_date)
            THEN 'Late Delivery'
        WHEN v.freight_value /
            NULLIF(v.merchandise_value +
            v.freight_value, 0) > 0.25
            THEN 'High Freight Burden'
        ELSE 'Other or Unknown'
    END AS diagnostic_flag
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN order_reviews r ON o.order_id = r.order_id
LEFT JOIN order_values v ON o.order_id = v.order_id
WHERE r.average_review_score <= 2
ORDER BY o.order_id;
