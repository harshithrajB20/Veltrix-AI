
-- =====================================================
-- VELTRIX AI
-- Module 02: Monthly Sales and Growth Analysis
-- Database: MySQL 8.0
-- Currency: BRL
-- Scope: Delivered orders
-- =====================================================

USE veltrix_ai;


-- =====================================================
-- 1. Monthly Sales Performance
-- =====================================================

WITH item_totals AS (
    SELECT
        order_id,
        COUNT(*) AS items_sold,
        SUM(price) AS merchandise_value,
        SUM(freight_value) AS freight_value
    FROM order_items
    GROUP BY order_id
),

payment_totals AS (
    SELECT
        order_id,
        SUM(payment_value) AS payment_value
    FROM payments
    GROUP BY order_id
)

SELECT
    DATE_FORMAT(
        o.order_purchase_timestamp, '%Y-%m'
    ) AS sales_month,

    COUNT(*) AS total_orders,

    COUNT(DISTINCT c.customer_unique_id)
        AS unique_customers,

    SUM(COALESCE(i.items_sold, 0))
        AS items_sold,

    ROUND(
        SUM(COALESCE(i.merchandise_value, 0)), 2
    ) AS merchandise_value,

    ROUND(
        SUM(COALESCE(i.freight_value, 0)), 2
    ) AS freight_value,

    ROUND(
        SUM(COALESCE(p.payment_value, 0)), 2
    ) AS recorded_payments

FROM orders o

JOIN customers c
    ON o.customer_id = c.customer_id

LEFT JOIN item_totals i
    ON o.order_id = i.order_id

LEFT JOIN payment_totals p
    ON o.order_id = p.order_id

WHERE o.order_status = 'delivered'

GROUP BY sales_month

ORDER BY sales_month;


-- =====================================================
-- 2. Month-over-Month Sales Growth
-- Excludes first and last observed calendar months
-- =====================================================

WITH monthly_sales AS (
    SELECT
        CAST(
            DATE_FORMAT(
                o.order_purchase_timestamp,
                '%Y-%m-01'
            ) AS DATE
        ) AS sales_month,

        SUM(i.price) AS merchandise_value

    FROM orders o

    JOIN order_items i
        ON o.order_id = i.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY sales_month
),

complete_months AS (
    SELECT *
    FROM monthly_sales
    WHERE sales_month > (
        SELECT CAST(
            DATE_FORMAT(
                MIN(order_purchase_timestamp),
                '%Y-%m-01'
            ) AS DATE
        )
        FROM orders
    )
    AND sales_month < (
        SELECT CAST(
            DATE_FORMAT(
                MAX(order_purchase_timestamp),
                '%Y-%m-01'
            ) AS DATE
        )
        FROM orders
    )
),

growth AS (
    SELECT
        sales_month,
        merchandise_value,

        LAG(sales_month) OVER (
            ORDER BY sales_month
        ) AS previous_month,

        LAG(merchandise_value) OVER (
            ORDER BY sales_month
        ) AS previous_month_sales

    FROM complete_months
)

SELECT
    sales_month,

    ROUND(merchandise_value, 2)
        AS merchandise_value,

    ROUND(previous_month_sales, 2)
        AS previous_month_sales,

    CASE
        WHEN TIMESTAMPDIFF(
            MONTH, previous_month, sales_month
        ) = 1
        THEN ROUND(
            (merchandise_value - previous_month_sales)
            * 100.0 /
            NULLIF(previous_month_sales, 0),
            2
        )
        ELSE NULL
    END AS mom_growth_percentage

FROM growth

ORDER BY sales_month;


-- =====================================================
-- 3. Year-over-Year Sales Growth
-- =====================================================

WITH monthly_sales AS (
    SELECT
        CAST(
            DATE_FORMAT(
                o.order_purchase_timestamp,
                '%Y-%m-01'
            ) AS DATE
        ) AS sales_month,

        SUM(i.price) AS merchandise_value

    FROM orders o

    JOIN order_items i
        ON o.order_id = i.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY sales_month
)

SELECT
    current_year.sales_month,

    ROUND(current_year.merchandise_value, 2)
        AS current_year_sales,

    ROUND(previous_year.merchandise_value, 2)
        AS previous_year_sales,

    ROUND(
        (
            current_year.merchandise_value
            - previous_year.merchandise_value
        ) * 100.0 /
        NULLIF(previous_year.merchandise_value, 0),
        2
    ) AS yoy_growth_percentage

FROM monthly_sales current_year

JOIN monthly_sales previous_year
    ON previous_year.sales_month =
       DATE_SUB(
           current_year.sales_month,
           INTERVAL 1 YEAR
       )

WHERE previous_year.sales_month > (
    SELECT CAST(
        DATE_FORMAT(
            MIN(order_purchase_timestamp),
            '%Y-%m-01'
        ) AS DATE
    )
    FROM orders
)

AND current_year.sales_month < (
    SELECT CAST(
        DATE_FORMAT(
            MAX(order_purchase_timestamp),
            '%Y-%m-01'
        ) AS DATE
    )
    FROM orders
)

ORDER BY current_year.sales_month;


-- =====================================================
-- 4. Monthly Average Order Value
-- Merchandise-only AOV
-- =====================================================

WITH order_values AS (
    SELECT
        order_id,
        SUM(price) AS merchandise_value
    FROM order_items
    GROUP BY order_id
)

SELECT
    DATE_FORMAT(
        o.order_purchase_timestamp, '%Y-%m'
    ) AS sales_month,

    COUNT(*) AS total_orders,

    ROUND(SUM(v.merchandise_value), 2)
        AS total_merchandise_value,

    ROUND(AVG(v.merchandise_value), 2)
        AS average_order_value

FROM orders o

JOIN order_values v
    ON o.order_id = v.order_id

WHERE o.order_status = 'delivered'

GROUP BY sales_month

ORDER BY sales_month;


-- =====================================================
-- 5. Cumulative Merchandise Value
-- =====================================================

WITH monthly_sales AS (
    SELECT
        DATE_FORMAT(
            o.order_purchase_timestamp, '%Y-%m'
        ) AS sales_month,

        SUM(i.price) AS merchandise_value

    FROM orders o

    JOIN order_items i
        ON o.order_id = i.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY sales_month
)

SELECT
    sales_month,

    ROUND(merchandise_value, 2)
        AS monthly_sales,

    ROUND(
        SUM(merchandise_value) OVER (
            ORDER BY sales_month
            ROWS BETWEEN UNBOUNDED PRECEDING
            AND CURRENT ROW
        ),
        2
    ) AS cumulative_sales

FROM monthly_sales

ORDER BY sales_month;


-- =====================================================
-- 6. Rolling Three-Month Average
-- Requires three consecutive observed months
-- =====================================================

WITH monthly_sales AS (
    SELECT
        CAST(
            DATE_FORMAT(
                o.order_purchase_timestamp,
                '%Y-%m-01'
            ) AS DATE
        ) AS sales_month,

        SUM(i.price) AS merchandise_value

    FROM orders o

    JOIN order_items i
        ON o.order_id = i.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY sales_month
),

rolling_metrics AS (
    SELECT
        sales_month,
        merchandise_value,

        AVG(merchandise_value) OVER (
            ORDER BY sales_month
            ROWS BETWEEN 2 PRECEDING
            AND CURRENT ROW
        ) AS rolling_average,

        LAG(sales_month, 2) OVER (
            ORDER BY sales_month
        ) AS window_start_month

    FROM monthly_sales
)

SELECT
    sales_month,

    ROUND(merchandise_value, 2)
        AS monthly_sales,

    CASE
        WHEN TIMESTAMPDIFF(
            MONTH, window_start_month, sales_month
        ) = 2
        THEN ROUND(rolling_average, 2)
        ELSE NULL
    END AS rolling_three_month_average

FROM rolling_metrics

ORDER BY sales_month;


-- =====================================================
-- 7. Monthly Sales Performance Ranking
-- =====================================================

WITH monthly_sales AS (
    SELECT
        DATE_FORMAT(
            o.order_purchase_timestamp, '%Y-%m'
        ) AS sales_month,

        COUNT(DISTINCT o.order_id)
            AS total_orders,

        SUM(i.price) AS merchandise_value

    FROM orders o

    JOIN order_items i
        ON o.order_id = i.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY sales_month
)

SELECT
    sales_month,
    total_orders,

    ROUND(merchandise_value, 2)
        AS merchandise_value,

    DENSE_RANK() OVER (
        ORDER BY merchandise_value DESC
    ) AS sales_rank,

    DENSE_RANK() OVER (
        ORDER BY total_orders DESC
    ) AS order_volume_rank

FROM monthly_sales

ORDER BY sales_rank, sales_month;


-- =====================================================
-- 8. Seasonal Purchasing Patterns
-- Average across observed year-month combinations
-- =====================================================

WITH monthly_sales AS (
    SELECT
        YEAR(o.order_purchase_timestamp)
            AS sales_year,

        MONTH(o.order_purchase_timestamp)
            AS month_number,

        COUNT(DISTINCT o.order_id)
            AS total_orders,

        SUM(i.price) AS merchandise_value

    FROM orders o

    JOIN order_items i
        ON o.order_id = i.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY sales_year, month_number
)

SELECT
    month_number,

    MONTHNAME(
        STR_TO_DATE(
            CONCAT('2000-', month_number, '-01'),
            '%Y-%m-%d'
        )
    ) AS month_name,

    COUNT(*) AS observed_months,

    SUM(total_orders) AS total_orders,

    ROUND(SUM(merchandise_value), 2)
        AS total_merchandise_value,

    ROUND(AVG(total_orders), 2)
        AS average_monthly_orders,

    ROUND(AVG(merchandise_value), 2)
        AS average_monthly_sales

FROM monthly_sales

GROUP BY month_number

ORDER BY month_number;
