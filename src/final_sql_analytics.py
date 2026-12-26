
"""
VELTRIX AI - Final SQL Analytics

Phase 6.11:
    Reusable analytical views
    Query performance benchmarking
    Dashboard-ready datasets

Phase 6.12:
    Consolidated business recommendations
    Final validation
"""

from decimal import Decimal
from statistics import median
from time import perf_counter

import pandas as pd
from sqlalchemy import text

from database import get_engine

from advanced_analytics import (
    decimal_sum,
    read_report,
    REPORT_DIR
)

from sql_analytics import SQL_DIR, load_queries


VIEW_FILE = (
    SQL_DIR.parent / "views" / "analytics_views.sql"
)

OUTPUT_DIR = REPORT_DIR / "final_sql"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


VIEWS = [
    "vw_order_financials",
    "vw_order_analytics",
    "vw_monthly_business",
    "vw_customer_rfm",
    "vw_product_performance",
    "vw_seller_performance",
    "vw_delivery_analytics",
    "vw_regional_performance",
]


def create_views(connection):

    statements = load_queries(VIEW_FILE)

    if len(statements) != len(VIEWS):
        raise ValueError(
            "Unexpected number of view definitions."
        )

    print("\nCREATING ANALYTICAL VIEWS")

    for name, statement in zip(VIEWS, statements):

        connection.execute(text(statement))

        print(f"[PASS] Created {name}")

    connection.commit()


def export_views(connection):

    results = {}
    summary = []

    print("\nEXPORTING DASHBOARD DATASETS")

    for name in VIEWS:

        start = perf_counter()

        df = pd.read_sql_query(
            text(f"SELECT * FROM {name}"),
            connection,
            coerce_float=False
        )

        df.to_csv(
            OUTPUT_DIR / f"{name}.csv",
            index=False
        )

        results[name] = df

        duration = round(
            perf_counter() - start, 4
        )

        summary.append({
            "view_name": name,
            "rows": len(df),
            "columns": len(df.columns),
            "duration_seconds": duration,
            "status": "PASS"
        })

        print(
            f"[PASS] {name:<30} "
            f"{len(df):>7} rows | "
            f"{duration:.2f}s"
        )

    pd.DataFrame(summary).to_csv(
        OUTPUT_DIR / "view_export_summary.csv",
        index=False
    )

    return results


def validate_views(results):

    finance = results["vw_order_financials"]
    orders = results["vw_order_analytics"]
    monthly = results["vw_monthly_business"]
    rfm = results["vw_customer_rfm"]
    products = results["vw_product_performance"]
    sellers = results["vw_seller_performance"]
    delivery = results["vw_delivery_analytics"]
    regional = results["vw_regional_performance"]

    previous_sales = read_report(
        "monthly_sales/monthly_sales_performance.csv"
    )

    previous_customers = read_report(
        "customer_retention/"
        "customer_retention_overview.csv"
    ).iloc[0]

    expected_sales = decimal_sum(
        previous_sales["merchandise_value"]
    )

    expected_freight = decimal_sum(
        previous_sales["freight_value"]
    )

    expected_items = int(
        previous_sales["items_sold"].astype(int).sum()
    )

    expected_orders = int(
        previous_sales["total_orders"].astype(int).sum()
    )

    checks = {

        "financial_order_count":
            len(finance) == 99441,

        "financial_order_uniqueness":
            finance["order_id"].is_unique,

        "central_order_count":
            len(orders) == 99441,

        "central_order_uniqueness":
            orders["order_id"].is_unique,

        "financial_payment_total":
            decimal_sum(finance["recorded_payment"])
            == Decimal("16008872.12"),

        "financial_difference":
            decimal_sum(finance["payment_difference"])
            == Decimal("165318.88"),

        "reconciled_order_count":
            int(finance["reconciliation_status"]
                .eq("Reconciled").sum()) == 98362,

        "monthly_sales_total":
            decimal_sum(monthly["merchandise_value"])
            == expected_sales,

        "monthly_freight_total":
            decimal_sum(monthly["freight_value"])
            == expected_freight,

        "monthly_order_count":
            int(monthly["delivered_orders"].sum())
            == expected_orders,

        "monthly_item_count":
            int(monthly["items_sold"].sum())
            == expected_items,

        "rfm_customer_count":
            len(rfm) == int(
                previous_customers["total_customers"]
            ),

        "rfm_customer_uniqueness":
            rfm["customer_unique_id"].is_unique,

        "rfm_frequency_total":
            int(rfm["frequency"].sum())
            == expected_orders,

        "rfm_monetary_total":
            decimal_sum(rfm["monetary"])
            == expected_sales,

        "rfm_recency_validity":
            rfm["recency"].ge(1).all(),

        "rfm_frequency_validity":
            rfm["frequency"].ge(1).all(),

        "rfm_monetary_validity":
            rfm["monetary"].ge(0).all(),

        "product_count":
            len(products) == 32951
            and products["product_id"].is_unique,

        "product_sales_total":
            decimal_sum(products["merchandise_value"])
            == expected_sales,

        "product_item_total":
            int(products["items_sold"].sum())
            == expected_items,

        "seller_count":
            len(sellers) == 3095
            and sellers["seller_id"].is_unique,

        "seller_sales_total":
            decimal_sum(sellers["merchandise_value"])
            == expected_sales,

        "seller_item_total":
            int(sellers["items_sold"].sum())
            == expected_items,

        "delivery_count":
            len(delivery) == 96470
            and delivery["order_id"].is_unique,

        "late_delivery_count":
            int(delivery["delivery_status"]
                .eq("Late").sum()) == 6534,

        "delivery_duration_validity":
            delivery["delivery_days"].ge(0).all(),

        "regional_coverage":
            len(regional) == 27,

        "regional_sales_total":
            decimal_sum(regional["merchandise_value"])
            == expected_sales,

        "regional_order_count":
            int(regional["delivered_orders"].sum())
            == expected_orders
    }

    validation = pd.DataFrame([
        {
            "validation_check": name,
            "status": "PASS" if passed else "FAIL"
        }
        for name, passed in checks.items()
    ])

    validation.to_csv(
        OUTPUT_DIR / "final_view_validation.csv",
        index=False
    )

    print("\nFINAL VIEW VALIDATION")
    print(validation.to_string(index=False))

    passed = int(
        validation["status"].eq("PASS").sum()
    )

    print(
        f"\nValidation checks: "
        f"{passed}/{len(validation)}"
    )

    if not all(checks.values()):
        raise ValueError(
            "Final view validation failed."
        )

    return validation


def benchmark_queries(connection):

    # Equivalent queries:
    # Function-based filtering vs range filtering.
    # Range filtering can use a timestamp index.

    benchmarks = {

        "function_based_date_filter": """
            SELECT COUNT(*) AS total_orders
            FROM orders
            WHERE YEAR(order_purchase_timestamp) = 2018
                AND MONTH(order_purchase_timestamp) = 7
        """,

        "index_friendly_date_filter": """
            SELECT COUNT(*) AS total_orders
            FROM orders
            WHERE order_purchase_timestamp >= '2018-07-01'
                AND order_purchase_timestamp < '2018-08-01'
        """
    }

    timings = []
    plans = []
    query_results = {}

    print("\nQUERY PERFORMANCE BENCHMARK")

    for name, query in benchmarks.items():

        plan = pd.read_sql_query(
            text("EXPLAIN " + query),
            connection
        )

        plan.insert(0, "query_name", name)
        plans.append(plan)

        # Warm-up execution
        connection.execute(text(query)).scalar_one()

        durations = []

        for _ in range(7):

            start = perf_counter()

            value = connection.execute(
                text(query)
            ).scalar_one()

            durations.append(
                (perf_counter() - start) * 1000
            )

        query_results[name] = int(value)

        timings.append({
            "query_name": name,
            "result_count": int(value),
            "median_execution_ms": round(
                median(durations), 4
            ),
            "minimum_execution_ms": round(
                min(durations), 4
            ),
            "maximum_execution_ms": round(
                max(durations), 4
            ),
            "runs": len(durations)
        })

    if len(set(query_results.values())) != 1:
        raise ValueError(
            "Benchmark queries returned different results."
        )

    benchmark = pd.DataFrame(timings)

    benchmark.to_csv(
        OUTPUT_DIR / "query_performance_benchmark.csv",
        index=False
    )

    pd.concat(plans, ignore_index=True).to_csv(
        OUTPUT_DIR / "query_execution_plans.csv",
        index=False
    )

    print(benchmark.to_string(index=False))

    baseline = timings[0]["median_execution_ms"]
    optimized = timings[1]["median_execution_ms"]

    if optimized > 0:
        print(
            f"\nObserved speed ratio: "
            f"{baseline / optimized:.2f}x"
        )

    return benchmark


def export_index_inventory(connection):

    query = """
        SELECT
            TABLE_NAME AS table_name,
            INDEX_NAME AS index_name,
            NON_UNIQUE AS non_unique,
            SEQ_IN_INDEX AS column_position,
            COLUMN_NAME AS column_name,
            INDEX_TYPE AS index_type
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = DATABASE()
        ORDER BY
            TABLE_NAME,
            INDEX_NAME,
            SEQ_IN_INDEX
    """

    indexes = pd.read_sql_query(
        text(query),
        connection
    )

    indexes.to_csv(
        OUTPUT_DIR / "database_index_inventory.csv",
        index=False
    )

    print("\nINDEX INVENTORY")

    print(
        indexes[
            ["table_name", "index_name"]
        ].drop_duplicates().to_string(index=False)
    )


def generate_recommendations(results):

    sellers = results["vw_seller_performance"]
    products = results["vw_product_performance"]
    regional = results["vw_regional_performance"]
    rfm = results["vw_customer_rfm"]
    finance = results["vw_order_financials"]

    delivery_reviews = read_report(
        "customer_satisfaction/"
        "delivery_vs_satisfaction.csv"
    ).set_index("delivery_status")

    on_time_negative = float(
        delivery_reviews.loc[
            "On Time", "negative_review_rate"
        ]
    )

    late_negative = float(
        delivery_reviews.loc[
            "Late", "negative_review_rate"
        ]
    )

    repeat_rate = (
        rfm["frequency"].gt(1).mean() * 100
    )

    active_sellers = sellers[
        sellers["delivered_orders"] > 0
    ]

    active_sellers = active_sellers.sort_values(
        "merchandise_value",
        ascending=False
    )

    total_sales = decimal_sum(
        active_sellers["merchandise_value"]
    )

    cumulative = (
        active_sellers["merchandise_value"].cumsum()
    )

    core_seller_count = int(
        (
            cumulative
            - active_sellers["merchandise_value"]
            < total_sales * Decimal("0.80")
        ).sum()
    )

    category_sales = (
        products.groupby("category")["merchandise_value"]
        .sum()
        .sort_values(ascending=False)
    )

    leading_category = category_sales.index[0]

    leading_region = regional.sort_values(
        "merchandise_value",
        ascending=False
    ).iloc[0]

    missing_items = finance[
        finance["reconciliation_status"]
        == "Missing Item Records"
    ]

    missing_value = decimal_sum(
        missing_items["payment_difference"]
    )

    recommendations = [

        {
            "priority": "High",
            "business_area": "Logistics",
            "finding": (
                f"Late delivery negative review rate: "
                f"{late_negative:.2f}% vs "
                f"{on_time_negative:.2f}% on time."
            ),
            "recommendation": (
                "Investigate late-delivery routes and "
                "test proactive delivery interventions."
            ),
            "success_metric": (
                "Late delivery rate and "
                "negative review rate"
            )
        },

        {
            "priority": "High",
            "business_area": "Finance",
            "finding": (
                f"{len(missing_items)} orders have "
                f"missing item records, associated with "
                f"BRL {missing_value:,.2f}."
            ),
            "recommendation": (
                "Investigate missing records and "
                "implement reconciliation monitoring."
            ),
            "success_metric": (
                "Unresolved reconciliation exceptions"
            )
        },

        {
            "priority": "High",
            "business_area": "Customer Retention",
            "finding": (
                f"Observed repeat purchase rate: "
                f"{repeat_rate:.2f}%."
            ),
            "recommendation": (
                "Test targeted second-purchase campaigns "
                "and RFM-based customer engagement."
            ),
            "success_metric": (
                "30-day and 90-day repeat purchase rates"
            )
        },

        {
            "priority": "High",
            "business_area": "Seller Management",
            "finding": (
                f"{core_seller_count} active sellers "
                f"contribute approximately 80% of sales."
            ),
            "recommendation": (
                "Monitor seller concentration and "
                "develop seller support programs."
            ),
            "success_metric": (
                "Seller concentration and service quality"
            )
        },

        {
            "priority": "Medium",
            "business_area": "Product Strategy",
            "finding": (
                f"Leading category: {leading_category}."
            ),
            "recommendation": (
                "Test category-specific marketing and "
                "cross-selling campaigns."
            ),
            "success_metric": (
                "Incremental merchandise value"
            )
        },

        {
            "priority": "Medium",
            "business_area": "Regional Strategy",
            "finding": (
                f"Leading customer state: "
                f"{leading_region['customer_state']}."
            ),
            "recommendation": (
                "Evaluate regional fulfillment options "
                "using demand and logistics data."
            ),
            "success_metric": (
                "Delivery duration and freight burden"
            )
        }
    ]

    report = pd.DataFrame(recommendations)

    report.to_csv(
        OUTPUT_DIR / "business_recommendations.csv",
        index=False
    )

    markdown = [
        "# Veltrix AI - Business Recommendations",
        "",
        "Historical marketplace analytics.",
        "Recommendations are hypotheses for testing.",
        ""
    ]

    for item in recommendations:

        markdown.extend([
            f"## {item['business_area']}",
            "",
            f"Priority: {item['priority']}",
            "",
            f"Finding: {item['finding']}",
            "",
            f"Recommendation: {item['recommendation']}",
            "",
            f"Success metric: {item['success_metric']}",
            ""
        ])

    (OUTPUT_DIR / "business_recommendations.md").write_text(
        "\n".join(markdown),
        encoding="utf-8"
    )

    print("\nBUSINESS RECOMMENDATIONS")

    print(
        report[
            ["priority", "business_area", "finding"]
        ].to_string(index=False)
    )


def run_final_sql_analytics():

    start = perf_counter()

    print("=" * 70)
    print("VELTRIX AI - FINAL SQL ANALYTICS")
    print("=" * 70)

    engine = get_engine()

    try:

        with engine.connect() as connection:

            create_views(connection)

            results = export_views(connection)

            validation = validate_views(results)

            benchmark_queries(connection)

            export_index_inventory(connection)

        generate_recommendations(results)

        print("\n" + "=" * 70)
        print("FINAL SQL PHASE SUMMARY")
        print("=" * 70)

        print(f"SQL views created: {len(VIEWS)}")
        print(f"Datasets exported: {len(results)}")

        print(
            f"Validation checks: "
            f"{len(validation)}/{len(validation)}"
        )

        print("Benchmark query variants: 2")
        print("Business recommendations: 6")

        print(
            f"Total execution time: "
            f"{perf_counter() - start:.2f} seconds"
        )

        print(f"Reports directory: {OUTPUT_DIR}")

        print(
            "\n[SUCCESS] Final SQL analytics completed."
        )

    finally:
        engine.dispose()


if __name__ == "__main__":

    try:
        run_final_sql_analytics()

    except Exception as error:
        print(f"[ERROR] {error}")
        raise SystemExit(1)
