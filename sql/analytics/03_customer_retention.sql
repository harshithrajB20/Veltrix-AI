
-- =====================================================
-- VELTRIX AI
-- Module 03: Customer Retention Analysis
-- Database: MySQL 8.0
-- Scope: Delivered orders
-- =====================================================

USE veltrix_ai;


-- =====================================================
-- 1. Customer Retention Overview
-- =====================================================

WITH customer_orders AS (
    SELECT
        c.customer_unique_id,
        COUNT(*) AS total_orders
    FROM orders o
    JOIN customers c
        ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)

SELECT
    COUNT(*) AS total_customers,

    SUM(CASE WHEN total_orders = 1
        THEN 1 ELSE 0 END)
        AS one_time_customers,

    SUM(CASE WHEN total_orders > 1
        THEN 1 ELSE 0 END)
        AS repeat_customers,

    ROUND(
        AVG(CASE WHEN total_orders > 1
            THEN 1.0 ELSE 0.0 END) * 100,
        2
    ) AS repeat_purchase_rate,

    ROUND(AVG(total_orders), 2)
        AS average_orders_per_customer,

    MAX(total_orders)
        AS maximum_customer_orders

FROM customer_orders;


-- =====================================================
-- 2. Purchase Frequency Distribution
-- =====================================================

WITH customer_orders AS (
    SELECT
        c.customer_unique_id,
        COUNT(*) AS total_orders
    FROM orders o
    JOIN customers c
        ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)

SELECT
    total_orders AS purchase_frequency,

    COUNT(*) AS customer_count,

    ROUND(
        COUNT(*) * 100.0 /
        (SELECT COUNT(*) FROM customer_orders),
        2
    ) AS customer_percentage

FROM customer_orders

GROUP BY total_orders

ORDER BY purchase_frequency;


-- =====================================================
-- 3. Monthly New vs Returning Customers
-- =====================================================

WITH customer_months AS (
    SELECT DISTINCT
        c.customer_unique_id,

        CAST(
            DATE_FORMAT(
                o.order_purchase_timestamp,
                '%Y-%m-01'
            ) AS DATE
        ) AS purchase_month

    FROM orders o

    JOIN customers c
        ON o.customer_id = c.customer_id

    WHERE o.order_status = 'delivered'
),

first_purchase AS (
    SELECT
        customer_unique_id,
        MIN(purchase_month) AS first_month

    FROM customer_months

    GROUP BY customer_unique_id
)

SELECT
    cm.purchase_month,

    COUNT(*) AS active_customers,

    SUM(
        CASE WHEN cm.purchase_month = fp.first_month
        THEN 1 ELSE 0 END
    ) AS new_customers,

    SUM(
        CASE WHEN cm.purchase_month > fp.first_month
        THEN 1 ELSE 0 END
    ) AS returning_customers,

    ROUND(
        AVG(
            CASE WHEN cm.purchase_month > fp.first_month
            THEN 1.0 ELSE 0.0 END
        ) * 100,
        2
    ) AS returning_customer_rate

FROM customer_months cm

JOIN first_purchase fp
    ON cm.customer_unique_id = fp.customer_unique_id

GROUP BY cm.purchase_month

ORDER BY cm.purchase_month;


-- =====================================================
-- 4. Customer Spending Segmentation
-- Merchandise value in BRL
-- =====================================================

WITH order_values AS (
    SELECT
        order_id,
        SUM(price) AS merchandise_value
    FROM order_items
    GROUP BY order_id
),

customer_values AS (
    SELECT
        c.customer_unique_id,

        SUM(COALESCE(v.merchandise_value, 0))
            AS total_spending

    FROM orders o

    JOIN customers c
        ON o.customer_id = c.customer_id

    LEFT JOIN order_values v
        ON o.order_id = v.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY c.customer_unique_id
),

segments AS (
    SELECT
        customer_unique_id,
        total_spending,

        CASE
            WHEN total_spending < 100
                THEN 'Low Value'
            WHEN total_spending < 300
                THEN 'Medium Value'
            WHEN total_spending < 1000
                THEN 'High Value'
            ELSE 'Premium Value'
        END AS customer_segment

    FROM customer_values
)

SELECT
    customer_segment,

    COUNT(*) AS total_customers,

    ROUND(SUM(total_spending), 2)
        AS total_merchandise_value,

    ROUND(AVG(total_spending), 2)
        AS average_customer_spending,

    ROUND(
        COUNT(*) * 100.0 /
        (SELECT COUNT(*) FROM segments),
        2
    ) AS customer_percentage,

    ROUND(
        SUM(total_spending) * 100.0 /
        NULLIF(
            (SELECT SUM(total_spending) FROM segments),
            0
        ),
        2
    ) AS merchandise_value_share

FROM segments

GROUP BY customer_segment

ORDER BY total_merchandise_value DESC;


-- =====================================================
-- 5. Historical Customer Lifetime Value
-- Observed spending, not predicted future CLV
-- =====================================================

WITH order_values AS (
    SELECT
        order_id,
        SUM(price) AS merchandise_value
    FROM order_items
    GROUP BY order_id
),

customer_lifetime AS (
    SELECT
        c.customer_unique_id,

        COUNT(*) AS total_orders,

        SUM(COALESCE(v.merchandise_value, 0))
            AS lifetime_spending,

        MIN(o.order_purchase_timestamp)
            AS first_purchase,

        MAX(o.order_purchase_timestamp)
            AS last_purchase

    FROM orders o

    JOIN customers c
        ON o.customer_id = c.customer_id

    LEFT JOIN order_values v
        ON o.order_id = v.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY c.customer_unique_id
)

SELECT
    CASE
        WHEN total_orders = 1 THEN 'One-time Customer'
        ELSE 'Repeat Customer'
    END AS customer_type,

    COUNT(*) AS customer_count,

    ROUND(SUM(lifetime_spending), 2)
        AS total_merchandise_value,

    ROUND(AVG(lifetime_spending), 2)
        AS average_historical_customer_value,

    ROUND(AVG(total_orders), 2)
        AS average_purchase_frequency,

    ROUND(
        AVG(DATEDIFF(last_purchase, first_purchase)),
        2
    ) AS average_observed_purchase_span_days

FROM customer_lifetime

GROUP BY customer_type;


-- =====================================================
-- 6. Monthly Customer Cohort Retention
-- Excludes sparse early periods and later periods
-- without observed delivered-order sales
-- =====================================================

WITH customer_activity AS (
    SELECT DISTINCT
        c.customer_unique_id,

        CAST(
            DATE_FORMAT(
                o.order_purchase_timestamp,
                '%Y-%m-01'
            ) AS DATE
        ) AS activity_month

    FROM orders o

    JOIN customers c
        ON o.customer_id = c.customer_id

    WHERE o.order_status = 'delivered'
),

customer_cohorts AS (
    SELECT
        customer_unique_id,
        MIN(activity_month) AS cohort_month

    FROM customer_activity

    GROUP BY customer_unique_id
),

cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(*) AS cohort_size

    FROM customer_cohorts

    WHERE cohort_month >= '2017-01-01'
        AND cohort_month <= '2018-08-01'

    GROUP BY cohort_month
),

cohort_activity AS (
    SELECT
        cc.cohort_month,

        TIMESTAMPDIFF(
            MONTH,
            cc.cohort_month,
            ca.activity_month
        ) AS month_number,

        COUNT(DISTINCT ca.customer_unique_id)
            AS retained_customers

    FROM customer_activity ca

    JOIN customer_cohorts cc
        ON ca.customer_unique_id =
           cc.customer_unique_id

    WHERE ca.activity_month <= '2018-08-01'

    GROUP BY cc.cohort_month, month_number
),

month_offsets AS (
    SELECT 0 AS month_number
    UNION ALL SELECT 1
    UNION ALL SELECT 2
    UNION ALL SELECT 3
    UNION ALL SELECT 4
    UNION ALL SELECT 5
    UNION ALL SELECT 6
    UNION ALL SELECT 7
    UNION ALL SELECT 8
    UNION ALL SELECT 9
    UNION ALL SELECT 10
    UNION ALL SELECT 11
    UNION ALL SELECT 12
)

SELECT
    cs.cohort_month,
    cs.cohort_size,
    mo.month_number,

    COALESCE(ca.retained_customers, 0)
        AS retained_customers,

    ROUND(
        COALESCE(ca.retained_customers, 0)
        * 100.0 / NULLIF(cs.cohort_size, 0),
        2
    ) AS retention_rate

FROM cohort_sizes cs

CROSS JOIN month_offsets mo

LEFT JOIN cohort_activity ca
    ON cs.cohort_month = ca.cohort_month
    AND mo.month_number = ca.month_number

WHERE DATE_ADD(
    cs.cohort_month,
    INTERVAL mo.month_number MONTH
) <= '2018-08-01'

ORDER BY cs.cohort_month, mo.month_number;


-- =====================================================
-- 7. Time Between Customer Purchases
-- =====================================================

WITH purchase_history AS (
    SELECT
        c.customer_unique_id,
        o.order_id,
        o.order_purchase_timestamp,

        LAG(o.order_purchase_timestamp) OVER (
            PARTITION BY c.customer_unique_id
            ORDER BY o.order_purchase_timestamp,
                     o.order_id
        ) AS previous_purchase

    FROM orders o

    JOIN customers c
        ON o.customer_id = c.customer_id

    WHERE o.order_status = 'delivered'
),

purchase_intervals AS (
    SELECT
        customer_unique_id,

        TIMESTAMPDIFF(
            SECOND,
            previous_purchase,
            order_purchase_timestamp
        ) / 86400.0 AS days_between_purchases

    FROM purchase_history

    WHERE previous_purchase IS NOT NULL
)

SELECT
    COUNT(*) AS repeat_purchase_intervals,

    COUNT(DISTINCT customer_unique_id)
        AS repeat_customers,

    ROUND(AVG(days_between_purchases), 2)
        AS average_days_between_purchases,

    ROUND(MIN(days_between_purchases), 2)
        AS minimum_purchase_gap,

    ROUND(MAX(days_between_purchases), 2)
        AS maximum_purchase_gap,

    ROUND(
        AVG(
            CASE WHEN days_between_purchases <= 30
            THEN 1.0 ELSE 0.0 END
        ) * 100,
        2
    ) AS intervals_within_30_days_percentage

FROM purchase_intervals;


-- =====================================================
-- 8. Top 100 High-Value Customers
-- =====================================================

WITH order_values AS (
    SELECT
        order_id,
        SUM(price) AS merchandise_value
    FROM order_items
    GROUP BY order_id
),

customer_values AS (
    SELECT
        c.customer_unique_id,

        COUNT(*) AS total_orders,

        SUM(COALESCE(v.merchandise_value, 0))
            AS lifetime_spending,

        MIN(o.order_purchase_timestamp)
            AS first_purchase,

        MAX(o.order_purchase_timestamp)
            AS last_purchase

    FROM orders o

    JOIN customers c
        ON o.customer_id = c.customer_id

    LEFT JOIN order_values v
        ON o.order_id = v.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY c.customer_unique_id
)

SELECT
    DENSE_RANK() OVER (
        ORDER BY lifetime_spending DESC
    ) AS customer_rank,

    customer_unique_id,
    total_orders,

    ROUND(lifetime_spending, 2)
        AS lifetime_spending,

    ROUND(
        lifetime_spending /
        NULLIF(total_orders, 0),
        2
    ) AS average_order_value,

    first_purchase,
    last_purchase

FROM customer_values

ORDER BY customer_rank, customer_unique_id

LIMIT 100;


-- =====================================================
-- 9. Customer Inactivity Analysis
-- Reference date: End of observed delivered sales
-- =====================================================

WITH customer_activity AS (
    SELECT
        c.customer_unique_id,

        COUNT(*) AS total_orders,

        MAX(o.order_purchase_timestamp)
            AS last_purchase

    FROM orders o

    JOIN customers c
        ON o.customer_id = c.customer_id

    WHERE o.order_status = 'delivered'

    GROUP BY c.customer_unique_id
),

reference_date AS (
    SELECT
        DATE_ADD(
            DATE(MAX(order_purchase_timestamp)),
            INTERVAL 1 DAY
        ) AS analysis_date

    FROM orders

    WHERE order_status = 'delivered'
),

customer_recency AS (
    SELECT
        ca.customer_unique_id,
        ca.total_orders,

        DATEDIFF(
            rd.analysis_date,
            ca.last_purchase
        ) AS recency_days

    FROM customer_activity ca

    CROSS JOIN reference_date rd
),

customer_status AS (
    SELECT
        customer_unique_id,
        total_orders,
        recency_days,

        CASE
            WHEN recency_days <= 30
                THEN 'Recently Active'
            WHEN recency_days <= 90
                THEN 'Cooling'
            WHEN recency_days <= 180
                THEN 'Inactive'
            ELSE 'Long-term Inactive'
        END AS activity_status

    FROM customer_recency
)

SELECT
    activity_status,

    COUNT(*) AS customer_count,

    SUM(
        CASE WHEN total_orders > 1
        THEN 1 ELSE 0 END
    ) AS repeat_customers,

    ROUND(AVG(recency_days), 2)
        AS average_recency_days,

    ROUND(
        COUNT(*) * 100.0 /
        (SELECT COUNT(*) FROM customer_status),
        2
    ) AS customer_percentage

FROM customer_status

GROUP BY activity_status

ORDER BY average_recency_days;
