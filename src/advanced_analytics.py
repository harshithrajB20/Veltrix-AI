
"""
VELTRIX AI - Advanced Analytics Engine

Batch 1:
    Seller Performance
    Logistics Intelligence
    Customer Satisfaction

Reusable SQL execution, CSV reporting,
cross-module reconciliation and validation.
"""

from decimal import Decimal
from time import perf_counter

import pandas as pd
from sqlalchemy import text

from database import get_engine
from sql_analytics import load_queries, SQL_DIR, REPORT_DIR


MODULES = {
    "seller_performance": {
        "sql_file": "05_seller_performance.sql",
        "queries": [
            "seller_performance_overview",
            "top_100_sellers",
            "seller_sales_concentration",
            "monthly_seller_growth",
            "seller_delivery_performance",
            "seller_customer_satisfaction",
            "seller_cancellation_exposure",
            "seller_geographic_performance",
            "seller_portfolio_diversity",
            "seller_performance_scorecard",
        ]
    },

    "logistics": {
        "sql_file": "06_logistics.sql",
        "queries": [
            "delivery_performance_overview",
            "monthly_delivery_performance",
            "regional_delivery_performance",
            "delivery_speed_distribution",
            "delay_severity_distribution",
            "fulfillment_stage_duration",
            "regional_freight_analysis",
            "route_delivery_comparison",
            "category_delivery_performance",
            "regional_logistics_risk",
        ]
    },

    "customer_satisfaction": {
        "sql_file": "07_customer_satisfaction.sql",
        "queries": [
            "review_overview",
            "review_score_distribution",
            "monthly_customer_satisfaction",
            "delivery_vs_satisfaction",
            "delay_vs_satisfaction",
            "order_status_vs_satisfaction",
            "freight_vs_satisfaction",
            "review_comment_participation",
            "regional_customer_satisfaction",
            "negative_review_diagnostics",
        ]
    }
}


def decimal_sum(series):
    return sum(
        (Decimal(str(v)) for v in series),
        Decimal("0.00")
    )


def read_report(relative_path):
    return pd.read_csv(
        REPORT_DIR / relative_path,
        dtype=str
    )


def execute_module(connection, module_name, config):

    output_dir = REPORT_DIR / module_name
    output_dir.mkdir(parents=True, exist_ok=True)

    queries = load_queries(
        SQL_DIR / config["sql_file"]
    )

    names = config["queries"]

    if len(queries) != len(names):
        raise ValueError(
            f"{module_name}: expected {len(names)} "
            f"queries, found {len(queries)}"
        )

    print("\n" + "=" * 70)
    print(module_name.upper())
    print("=" * 70)

    results = {}
    summary = []

    for name, query in zip(names, queries):

        start = perf_counter()

        df = pd.read_sql_query(
            text(query),
            connection,
            coerce_float=False
        )

        df.to_csv(
            output_dir / f"{name}.csv",
            index=False
        )

        results[name] = df

        duration = round(
            perf_counter() - start, 4
        )

        summary.append({
            "module": module_name,
            "query_name": name,
            "result_rows": len(df),
            "result_columns": len(df.columns),
            "duration_seconds": duration,
            "status": "PASS"
        })

        print(
            f"[PASS] {name:<38} "
            f"{len(df):>7} rows | "
            f"{duration:>8.2f}s"
        )

    pd.DataFrame(summary).to_csv(
        output_dir / f"{module_name}_summary.csv",
        index=False
    )

    return results, summary


def validate_batch(results):

    seller = results["seller_performance"]
    logistics = results["logistics"]
    satisfaction = results["customer_satisfaction"]

    previous_sales = read_report(
        "monthly_sales/monthly_sales_performance.csv"
    )

    executive_delivery = read_report(
        "delivery_performance.csv"
    ).iloc[0]

    executive_reviews = read_report(
        "customer_satisfaction.csv"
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

    seller_overview = seller[
        "seller_performance_overview"
    ]

    concentration = seller[
        "seller_sales_concentration"
    ]

    scorecard = seller[
        "seller_performance_scorecard"
    ]

    seller_geo = seller[
        "seller_geographic_performance"
    ]

    delivery = logistics[
        "delivery_performance_overview"
    ].iloc[0]

    monthly_delivery = logistics[
        "monthly_delivery_performance"
    ]

    regional_delivery = logistics[
        "regional_delivery_performance"
    ]

    delay = logistics[
        "delay_severity_distribution"
    ]

    freight = logistics[
        "regional_freight_analysis"
    ]

    routes = logistics[
        "route_delivery_comparison"
    ]

    review = satisfaction[
        "review_overview"
    ].iloc[0]

    distribution = satisfaction[
        "review_score_distribution"
    ]

    monthly_reviews = satisfaction[
        "monthly_customer_satisfaction"
    ]

    diagnostics = satisfaction[
        "negative_review_diagnostics"
    ]

    delivery_reviews = satisfaction[
        "delivery_vs_satisfaction"
    ]

    delay_reviews = satisfaction[
        "delay_vs_satisfaction"
    ]

    total_deliveries = int(
        delivery["evaluated_deliveries"]
    )

    total_reviews = int(
        review["total_reviews"]
    )

    checks = {

        "seller_count":
            len(seller_overview) == 3095,

        "seller_unique_ids":
            seller_overview["seller_id"].is_unique,

        "seller_sales_reconciliation":
            decimal_sum(
                seller_overview["merchandise_value"]
            ) == expected_sales,

        "seller_freight_reconciliation":
            decimal_sum(
                seller_overview["freight_value"]
            ) == expected_freight,

        "seller_item_reconciliation":
            int(seller_overview["items_sold"].sum())
            == expected_items,

        "seller_geographic_sales":
            decimal_sum(
                seller_geo["merchandise_value"]
            ) == expected_sales,

        "seller_concentration_total":
            not concentration.empty
            and decimal_sum(
                concentration["merchandise_value"]
            ) == expected_sales
            and Decimal(str(
                concentration["cumulative_share"].iloc[-1]
            )) == Decimal("100.00"),

        "seller_score_bounds":
            scorecard["performance_score"]
            .dropna().between(0, 100).all(),

        "delivery_count_reconciliation":
            total_deliveries == int(
                executive_delivery["evaluated_deliveries"]
            ),

        "delivery_status_reconciliation":
            int(delivery["on_time_orders"])
            + int(delivery["late_orders"])
            == total_deliveries,

        "monthly_delivery_reconciliation":
            int(monthly_delivery["evaluated_orders"].sum())
            == total_deliveries,

        "regional_delivery_reconciliation":
            int(regional_delivery["evaluated_orders"].sum())
            == total_deliveries,

        "late_delivery_reconciliation":
            int(delay["late_orders"].sum())
            == int(delivery["late_orders"])
            == int(executive_delivery["late_deliveries"]),

        "regional_freight_reconciliation":
            decimal_sum(
                freight["total_freight_value"]
            ) == expected_freight,

        "regional_item_reconciliation":
            int(freight["items_sold"].sum())
            == expected_items,

        "route_delivery_reconciliation":
            int(routes["evaluated_orders"].sum())
            == total_deliveries,

        "review_count_reconciliation":
            total_reviews == int(
                executive_reviews["total_reviews"]
            ),

        "review_sentiment_reconciliation":
            int(review["positive_reviews"])
            + int(review["neutral_reviews"])
            + int(review["negative_reviews"])
            == total_reviews,

        "review_distribution_reconciliation":
            int(distribution["total_reviews"].sum())
            == total_reviews,

        "monthly_review_reconciliation":
            int(monthly_reviews["total_reviews"].sum())
            == total_reviews,

        "review_score_bounds":
            distribution["review_score"]
            .between(1, 5).all(),

        "negative_diagnostic_unique_orders":
            diagnostics["order_id"].is_unique,

        "negative_diagnostic_score_bounds":
            diagnostics["average_review_score"]
            .between(1, 2).all(),

        "delivery_review_reconciliation":
            int(delivery_reviews["reviewed_orders"].sum())
            == int(delay_reviews["reviewed_orders"].sum())
            <= total_deliveries
    }

    validation = pd.DataFrame([
        {
            "validation_check": name,
            "status": "PASS" if passed else "FAIL"
        }
        for name, passed in checks.items()
    ])

    validation.to_csv(
        REPORT_DIR / "advanced_batch_1_validation.csv",
        index=False
    )

    print("\n" + "=" * 70)
    print("BATCH VALIDATION")
    print("=" * 70)

    print(validation.to_string(index=False))

    passed = int(
        validation["status"].eq("PASS").sum()
    )

    print(
        f"\nValidation checks passed: "
        f"{passed}/{len(validation)}"
    )

    if not all(checks.values()):
        raise ValueError(
            "Batch validation failed. "
            "Review the validation CSV."
        )

    return validation


def generate_business_summary(results):

    seller = results["seller_performance"]
    logistics = results["logistics"]
    satisfaction = results["customer_satisfaction"]

    overview = seller["seller_performance_overview"]
    concentration = seller["seller_sales_concentration"]
    scorecard = seller["seller_performance_scorecard"]

    delivery = logistics[
        "delivery_performance_overview"
    ].iloc[0]

    review = satisfaction[
        "review_overview"
    ].iloc[0]

    core_sellers = concentration[
        concentration["seller_segment"] == "Core Seller"
    ]

    metrics = {
        "registered_sellers": len(overview),

        "sellers_with_delivered_sales":
            int((overview["delivered_orders"] > 0).sum()),

        "total_merchandise_value":
            decimal_sum(overview["merchandise_value"]),

        "core_sellers": len(core_sellers),

        "core_seller_sales":
            decimal_sum(core_sellers["merchandise_value"]),

        "excellent_sellers":
            int(scorecard["seller_status"]
                .eq("Excellent").sum()),

        "high_risk_sellers":
            int(scorecard["seller_status"]
                .eq("High Risk").sum()),

        "insufficient_data_sellers":
            int(scorecard["seller_status"]
                .eq("Insufficient Data").sum()),

        "evaluated_deliveries":
            int(delivery["evaluated_deliveries"]),

        "average_delivery_days":
            delivery["average_delivery_days"],

        "on_time_delivery_rate":
            delivery["on_time_rate"],

        "late_orders":
            int(delivery["late_orders"]),

        "total_reviews":
            int(review["total_reviews"]),

        "average_review_score":
            review["average_review_score"],

        "positive_review_rate":
            review["positive_review_rate"],

        "negative_reviews":
            int(review["negative_reviews"])
    }

    business_summary = pd.DataFrame([
        {"metric": key, "value": value}
        for key, value in metrics.items()
    ])

    business_summary.to_csv(
        REPORT_DIR / "advanced_batch_1_business_summary.csv",
        index=False
    )

    diagnostics = satisfaction[
        "negative_review_diagnostics"
    ]

    diagnostic_summary = (
        diagnostics.groupby("diagnostic_flag")
        .size()
        .reset_index(name="negative_reviewed_orders")
        .sort_values(
            "negative_reviewed_orders",
            ascending=False
        )
    )

    diagnostic_summary.to_csv(
        REPORT_DIR /
        "advanced_batch_1_negative_review_summary.csv",
        index=False
    )

    print("\n" + "=" * 70)
    print("CONSOLIDATED BUSINESS SUMMARY")
    print("=" * 70)

    print(business_summary.to_string(index=False))

    print("\nSELLER SCORECARD DISTRIBUTION")
    print(scorecard["seller_status"].value_counts())

    print("\nDELIVERY VS CUSTOMER SATISFACTION")
    print(
        satisfaction["delivery_vs_satisfaction"]
        .to_string(index=False)
    )

    print("\nNEGATIVE REVIEW DIAGNOSTICS")
    print(diagnostic_summary.to_string(index=False))


def run_advanced_analytics():

    start = perf_counter()

    print("=" * 70)
    print("VELTRIX AI - ADVANCED ANALYTICS BATCH 1")
    print("=" * 70)

    engine = get_engine()

    results = {}
    summaries = []

    try:

        with engine.connect() as connection:

            for module_name, config in MODULES.items():

                module_results, module_summary = (
                    execute_module(
                        connection,
                        module_name,
                        config
                    )
                )

                results[module_name] = module_results
                summaries.extend(module_summary)

        validation = validate_batch(results)

        generate_business_summary(results)

        summary = pd.DataFrame(summaries)

        summary.to_csv(
            REPORT_DIR /
            "advanced_batch_1_execution_summary.csv",
            index=False
        )

        print("\n" + "=" * 70)
        print("FINAL BATCH SUMMARY")
        print("=" * 70)

        print(f"Modules completed: {len(MODULES)}")
        print(f"SQL queries executed: {len(summary)}")

        print(
            f"Validation checks: "
            f"{len(validation)}/{len(validation)}"
        )

        print(
            f"Total execution time: "
            f"{perf_counter() - start:.2f} seconds"
        )

        print(f"Reports directory: {REPORT_DIR}")

        print(
            "\n[SUCCESS] Advanced analytics "
            "batch 1 completed."
        )

    finally:
        engine.dispose()


if __name__ == "__main__":

    try:
        run_advanced_analytics()

    except Exception as error:
        print(f"[ERROR] {error}")
        raise SystemExit(1)
