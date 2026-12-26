
-- =====================================================
-- VELTRIX AI
-- Module 04: Product Category Performance Analysis
-- Database: MySQL 8.0
-- Currency: BRL
-- Sales scope: Delivered orders
-- =====================================================

USE veltrix_ai;


-- =====================================================
-- 1. Category Performance Overview
-- =====================================================

SELECT
    cat.product_category_name_english
        AS category,

    COUNT(DISTINCT p.product_id)
        AS products_sold,

    COUNT(DISTINCT o.order_id)
        AS total_orders,

    COUNT(*) AS items_sold,

    COUNT(DISTINCT c.customer_unique_id)
        AS unique_customers,

    ROUND(SUM(i.price), 2)
        AS merchandise_value,

    ROUND(SUM(i.freight_value), 2)
        AS freight_value,

    ROUND(AVG(i.price), 2)
        AS average_item_price

FROM order_items i

JOIN orders o
    ON i.order_id = o.order_id

JOIN products p
    ON i.product_id = p.product_id

JOIN categories cat
    ON p.product_category_name =
       cat.product_category_name

JOIN customers c
    ON o.customer_id = c.customer_id

WHERE o.order_status = 'delivered'

GROUP BY category

ORDER BY merchandise_value DESC;


-- =====================================================
-- 2. Top 20 Best-Selling Categories
-- =====================================================

WITH category_sales AS (
    SELECT
        cat.product_category_name_english
            AS category,

        COUNT(*) AS items_sold,

        COUNT(DISTINCT o.order_id)
            AS total_orders,

        SUM(i.price) AS merchandise_value

    FROM order_items i

    JOIN orders o
        ON i.order_id = o.order_id

    JOIN products p
        ON i.product_id = p.product_id

    JOIN categories cat
        ON p.product_category_name =
           cat.product_category_name

    WHERE o.order_status = 'delivered'

    GROUP BY category
)

SELECT
    DENSE_RANK() OVER (
        ORDER BY merchandise_value DESC
    ) AS sales_rank,

    DENSE_RANK() OVER (
        ORDER BY items_sold DESC
    ) AS volume_rank,

    category,
    total_orders,
    items_sold,

    ROUND(merchandise_value, 2)
        AS merchandise_value

FROM category_sales

ORDER BY sales_rank, category

LIMIT 20;


-- =====================================================
-- 3. Top 100 Products by Merchandise Value
-- =====================================================

WITH product_sales AS (
    SELECT
        p.product_id,

        cat.product_category_name_english
            AS category,

        COUNT(*) AS items_sold,

        COUNT(DISTINCT o.order_id)
            AS total_orders,

        COUNT(DISTINCT i.seller_id)
            AS active_sellers,

        SUM(i.price) AS merchandise_value,

        AVG(i.price) AS average_item_price

    FROM order_items i

    JOIN orders o
        ON i.order_id = o.order_id

    JOIN products p
        ON i.product_id = p.product_id

    JOIN categories cat
        ON p.product_category_name =
           cat.product_category_name

    WHERE o.order_status = 'delivered'

    GROUP BY p.product_id, category
)

SELECT
    DENSE_RANK() OVER (
        ORDER BY merchandise_value DESC
    ) AS product_rank,

    product_id,
    category,
    items_sold,
    total_orders,
    active_sellers,

    ROUND(merchandise_value, 2)
        AS merchandise_value,

    ROUND(average_item_price, 2)
        AS average_item_price

FROM product_sales

ORDER BY product_rank, product_id

LIMIT 100;


-- =====================================================
-- 4. Monthly Category Sales Trends
-- Includes valid consecutive-month growth comparisons
-- =====================================================

WITH monthly_category_sales AS (
    SELECT
        CAST(
            DATE_FORMAT(
                o.order_purchase_timestamp,
                '%Y-%m-01'
            ) AS DATE
        ) AS sales_month,

        cat.product_category_name_english
            AS category,

        COUNT(*) AS items_sold,

        COUNT(DISTINCT o.order_id)
            AS total_orders,

        SUM(i.price) AS merchandise_value

    FROM order_items i

    JOIN orders o
        ON i.order_id = o.order_id

    JOIN products p
        ON i.product_id = p.product_id

    JOIN categories cat
        ON p.product_category_name =
           cat.product_category_name

    WHERE o.order_status = 'delivered'

    AND o.order_purchase_timestamp >= '2017-01-01'

    AND o.order_purchase_timestamp < '2018-09-01'

    GROUP BY sales_month, category
),

growth_metrics AS (
    SELECT
        sales_month,
        category,
        items_sold,
        total_orders,
        merchandise_value,

        LAG(sales_month) OVER (
            PARTITION BY category
            ORDER BY sales_month
        ) AS previous_month,

        LAG(merchandise_value) OVER (
            PARTITION BY category
            ORDER BY sales_month
        ) AS previous_month_sales,

        LAG(total_orders) OVER (
            PARTITION BY category
            ORDER BY sales_month
        ) AS previous_month_orders

    FROM monthly_category_sales
)

SELECT
    sales_month,
    category,
    items_sold,
    total_orders,

    ROUND(merchandise_value, 2)
        AS merchandise_value,

    ROUND(previous_month_sales, 2)
        AS previous_month_sales,

    CASE
        WHEN previous_month IS NULL
            THEN NULL

        WHEN TIMESTAMPDIFF(
            MONTH, previous_month, sales_month
        ) <> 1
            THEN NULL

        WHEN previous_month_orders < 10
            THEN NULL

        ELSE ROUND(
            (merchandise_value - previous_month_sales)
            * 100.0 /
            NULLIF(previous_month_sales, 0),
            2
        )
    END AS mom_growth_percentage,

    CASE
        WHEN previous_month IS NULL
            THEN 'No Previous Period'

        WHEN TIMESTAMPDIFF(
            MONTH, previous_month, sales_month
        ) <> 1
            THEN 'Missing Comparison Month'

        WHEN previous_month_orders < 10
            THEN 'Low Volume Baseline'

        WHEN previous_month_sales = 0
            THEN 'Zero Sales Baseline'

        ELSE 'Valid Comparison'
    END AS growth_quality_flag

FROM growth_metrics

ORDER BY category, sales_month;


-- =====================================================
-- 5. Category Sales Contribution
-- =====================================================

WITH category_sales AS (
    SELECT
        cat.product_category_name_english
            AS category,

        COUNT(*) AS items_sold,

        SUM(i.price) AS merchandise_value

    FROM order_items i

    JOIN orders o
        ON i.order_id = o.order_id

    JOIN products p
        ON i.product_id = p.product_id

    JOIN categories cat
        ON p.product_category_name =
           cat.product_category_name

    WHERE o.order_status = 'delivered'

    GROUP BY category
)

SELECT
    category,
    items_sold,

    ROUND(merchandise_value, 2)
        AS merchandise_value,

    ROUND(
        merchandise_value * 100.0 /
        NULLIF(SUM(merchandise_value) OVER (), 0),
        2
    ) AS merchandise_value_share,

    ROUND(
        items_sold * 100.0 /
        NULLIF(SUM(items_sold) OVER (), 0),
        2
    ) AS item_volume_share

FROM category_sales

ORDER BY merchandise_value DESC;


-- =====================================================
-- 6. Pareto Analysis
-- Includes category crossing the 80% threshold
-- =====================================================

WITH category_sales AS (
    SELECT
        cat.product_category_name_english
            AS category,

        SUM(i.price) AS merchandise_value

    FROM order_items i

    JOIN orders o
        ON i.order_id = o.order_id

    JOIN products p
        ON i.product_id = p.product_id

    JOIN categories cat
        ON p.product_category_name =
           cat.product_category_name

    WHERE o.order_status = 'delivered'

    GROUP BY category
),

cumulative_metrics AS (
    SELECT
        category,
        merchandise_value,

        ROW_NUMBER() OVER (
            ORDER BY merchandise_value DESC,
                     category
        ) AS category_rank,

        SUM(merchandise_value) OVER ()
            AS total_merchandise_value,

        SUM(merchandise_value) OVER (
            ORDER BY merchandise_value DESC,
                     category
            ROWS BETWEEN UNBOUNDED PRECEDING
            AND CURRENT ROW
        ) AS cumulative_value

    FROM category_sales
)

SELECT
    category_rank,
    category,

    ROUND(merchandise_value, 2)
        AS merchandise_value,

    ROUND(
        merchandise_value * 100.0 /
        NULLIF(total_merchandise_value, 0),
        2
    ) AS merchandise_value_share,

    ROUND(cumulative_value, 2)
        AS cumulative_merchandise_value,

    ROUND(
        cumulative_value * 100.0 /
        NULLIF(total_merchandise_value, 0),
        2
    ) AS cumulative_sales_percentage,

    CASE
        WHEN (
            cumulative_value - merchandise_value
        ) < total_merchandise_value * 0.80
            THEN 'Core Category'

        ELSE 'Long-tail Category'
    END AS pareto_segment

FROM cumulative_metrics

ORDER BY category_rank;


-- =====================================================
-- 7. Category Customer Satisfaction
-- Each reviewed order counted once per category
-- =====================================================

WITH order_reviews AS (
    SELECT
        order_id,

        AVG(review_score)
            AS average_order_review_score

    FROM reviews

    GROUP BY order_id
),

order_categories AS (
    SELECT DISTINCT
        o.order_id,

        cat.product_category_name_english
            AS category

    FROM orders o

    JOIN order_items i
        ON o.order_id = i.order_id

    JOIN products p
        ON i.product_id = p.product_id

    JOIN categories cat
        ON p.product_category_name =
           cat.product_category_name

    WHERE o.order_status = 'delivered'
)

SELECT
    oc.category,

    COUNT(*) AS total_orders,

    COUNT(r.order_id)
        AS reviewed_orders,

    ROUND(
        COUNT(r.order_id) * 100.0 /
        NULLIF(COUNT(*), 0),
        2
    ) AS review_coverage_percentage,

    ROUND(AVG(r.average_order_review_score), 2)
        AS average_review_score,

    SUM(
        CASE
            WHEN r.average_order_review_score >= 4
            THEN 1 ELSE 0
        END
    ) AS positive_reviewed_orders,

    SUM(
        CASE
            WHEN r.average_order_review_score <= 2
            THEN 1 ELSE 0
        END
    ) AS negative_reviewed_orders,

    ROUND(
        SUM(
            CASE
                WHEN r.average_order_review_score <= 2
                THEN 1 ELSE 0
            END
        ) * 100.0 /
        NULLIF(COUNT(r.order_id), 0),
        2
    ) AS negative_review_rate

FROM order_categories oc

LEFT JOIN order_reviews r
    ON oc.order_id = r.order_id

GROUP BY oc.category

ORDER BY average_review_score DESC;


-- =====================================================
-- 8. Category Freight Cost Analysis
-- =====================================================

SELECT
    cat.product_category_name_english
        AS category,

    COUNT(*) AS items_sold,

    ROUND(SUM(i.price), 2)
        AS merchandise_value,

    ROUND(SUM(i.freight_value), 2)
        AS total_freight_value,

    ROUND(AVG(i.freight_value), 2)
        AS average_item_freight,

    ROUND(
        SUM(i.freight_value) * 100.0 /
        NULLIF(
            SUM(i.price + i.freight_value),
            0
        ),
        2
    ) AS freight_value_percentage,

    CASE
        WHEN COUNT(*) < 100
            THEN 'Low Volume'

        WHEN SUM(i.freight_value) /
            NULLIF(
                SUM(i.price + i.freight_value),
                0
            ) > 0.25
            THEN 'High Freight Burden'

        ELSE 'Standard Freight Burden'
    END AS freight_status

FROM order_items i

JOIN orders o
    ON i.order_id = o.order_id

JOIN products p
    ON i.product_id = p.product_id

JOIN categories cat
    ON p.product_category_name =
       cat.product_category_name

WHERE o.order_status = 'delivered'

GROUP BY category

ORDER BY freight_value_percentage DESC;


-- =====================================================
-- 9. Category Performance Risk Assessment
-- =====================================================

WITH category_sales AS (
    SELECT
        cat.product_category_name_english
            AS category,

        COUNT(*) AS items_sold,

        COUNT(DISTINCT o.order_id)
            AS total_orders,

        SUM(i.price) AS merchandise_value,

        SUM(i.freight_value) AS freight_value

    FROM order_items i

    JOIN orders o
        ON i.order_id = o.order_id

    JOIN products p
        ON i.product_id = p.product_id

    JOIN categories cat
        ON p.product_category_name =
           cat.product_category_name

    WHERE o.order_status = 'delivered'

    GROUP BY category
),

order_reviews AS (
    SELECT
        order_id,
        AVG(review_score) AS review_score
    FROM reviews
    GROUP BY order_id
),

order_categories AS (
    SELECT DISTINCT
        o.order_id,

        cat.product_category_name_english
            AS category

    FROM orders o

    JOIN order_items i
        ON o.order_id = i.order_id

    JOIN products p
        ON i.product_id = p.product_id

    JOIN categories cat
        ON p.product_category_name =
           cat.product_category_name

    WHERE o.order_status = 'delivered'
),

category_reviews AS (
    SELECT
        oc.category,

        COUNT(*) AS reviewed_orders,

        AVG(r.review_score)
            AS average_review_score

    FROM order_categories oc

    JOIN order_reviews r
        ON oc.order_id = r.order_id

    GROUP BY oc.category
)

SELECT
    s.category,
    s.items_sold,
    s.total_orders,

    ROUND(s.merchandise_value, 2)
        AS merchandise_value,

    COALESCE(r.reviewed_orders, 0)
        AS reviewed_orders,

    ROUND(r.average_review_score, 2)
        AS average_review_score,

    ROUND(
        s.freight_value * 100.0 /
        NULLIF(
            s.merchandise_value + s.freight_value,
            0
        ),
        2
    ) AS freight_value_percentage,

    CASE
        WHEN s.total_orders < 100
            THEN 'Insufficient Sales Volume'

        WHEN COALESCE(r.reviewed_orders, 0) < 30
            THEN 'Insufficient Review Data'

        WHEN r.average_review_score < 3.5
            AND s.freight_value /
                NULLIF(
                    s.merchandise_value
                    + s.freight_value,
                    0
                ) > 0.25
            THEN 'High Priority Review'

        WHEN r.average_review_score < 3.5
            THEN 'Customer Satisfaction Risk'

        WHEN s.freight_value /
            NULLIF(
                s.merchandise_value
                + s.freight_value,
                0
            ) > 0.25
            THEN 'Freight Cost Risk'

        ELSE 'No Threshold Breach'
    END AS performance_status

FROM category_sales s

LEFT JOIN category_reviews r
    ON s.category = r.category

ORDER BY merchandise_value DESC;


-- =====================================================
-- 10. Product Catalogue Utilization
-- =====================================================

WITH delivered_products AS (
    SELECT DISTINCT
        i.product_id

    FROM order_items i

    JOIN orders o
        ON i.order_id = o.order_id

    WHERE o.order_status = 'delivered'
)

SELECT
    cat.product_category_name_english
        AS category,

    COUNT(p.product_id)
        AS catalogue_products,

    COUNT(dp.product_id)
        AS products_with_delivered_sales,

    COUNT(p.product_id) - COUNT(dp.product_id)
        AS products_without_delivered_sales,

    ROUND(
        COUNT(dp.product_id) * 100.0 /
        NULLIF(COUNT(p.product_id), 0),
        2
    ) AS catalogue_utilization_rate

FROM categories cat

LEFT JOIN products p
    ON cat.product_category_name =
       p.product_category_name

LEFT JOIN delivered_products dp
    ON p.product_id = dp.product_id

GROUP BY category

ORDER BY catalogue_utilization_rate DESC;
