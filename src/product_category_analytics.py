
"""
Veltrix AI - Product Category Analytics

Analyzes category performance, product demand,
sales concentration, freight burden, customer
satisfaction and catalogue utilization.
"""

from decimal import Decimal
from time import perf_counter

import pandas as pd
from sqlalchemy import text

from database import get_engine
from sql_analytics import (
    load_queries,
    SQL_DIR,
    REPORT_DIR
)


SQL_FILE = SQL_DIR / "04_product_category.sql"

CATEGORY_REPORT_DIR = (
    REPORT_DIR / "product_category"
)

CATEGORY_REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


QUERY_NAMES = [
    "category_performance_overview",
    "top_20_categories",
    "top_100_products",
    "monthly_category_sales",
    "category_sales_contribution",
    "category_pareto_analysis",
    "category_customer_satisfaction",
    "category_freight_analysis",
    "category_performance_risk",
    "product_catalogue_utilization",
]


def decimal_sum(series):
    """Calculate exact decimal financial totals."""

    return sum(
        (Decimal(str(value)) for value in series),
        Decimal("0.00")
    )


def validate_results(results):
    """Validate category analytics reports."""

    overview = results[
        "category_performance_overview"
    ]

    contribution = results[
        "category_sales_contribution"
    ]

    pareto = results[
        "category_pareto_analysis"
    ]

    freight = results[
        "category_freight_analysis"
    ]

    satisfaction = results[
        "category_customer_satisfaction"
    ]

    catalogue = results[
        "product_catalogue_utilization"
    ]

    monthly = results[
        "monthly_category_sales"
    ]

    risk = results[
        "category_performance_risk"
    ]

    monthly_report = (
        REPORT_DIR /
        "monthly_sales" /
        "monthly_sales_performance.csv"
    )

    if not monthly_report.is_file():
        raise FileNotFoundError(
            f"Required report not found: "
            f"{monthly_report}"
        )

    previous_sales = pd.read_csv(
        monthly_report,
        dtype={
            "merchandise_value": str,
            "freight_value": str
        }
    )

    total_sales = decimal_sum(
        overview["merchandise_value"]
    )

    previous_sales_total = decimal_sum(
        previous_sales["merchandise_value"]
    )

    total_freight = decimal_sum(
        overview["freight_value"]
    )

    previous_freight_total = decimal_sum(
        previous_sales["freight_value"]
    )

    total_items = int(
        overview["items_sold"].sum()
    )

    previous_total_items = int(
        previous_sales["items_sold"].sum()
    )

    category_set = set(
        overview["category"]
    )

    comparable_months = previous_sales[
        previous_sales["sales_month"]
        .between("2017-01", "2018-08")
    ]

    comparable_sales = decimal_sum(
        comparable_months["merchandise_value"]
    )

    checks = {

        "merchandise_value_reconciliation":
            total_sales == previous_sales_total,

        "freight_value_reconciliation":
            total_freight == previous_freight_total,

        "item_volume_reconciliation":
            total_items == previous_total_items,

        "category_sales_share_reconciliation":
            abs(
                decimal_sum(
                    contribution[
                        "merchandise_value_share"
                    ]
                ) - Decimal("100.00")
            ) <= Decimal("0.005") * len(contribution),

        "pareto_cumulative_total":
            not pareto.empty
            and Decimal(
                str(
                    pareto[
                        "cumulative_merchandise_value"
                    ].iloc[-1]
                )
            ) == total_sales
            and Decimal(
                str(
                    pareto[
                        "cumulative_sales_percentage"
                    ].iloc[-1]
                )
            ) == Decimal("100.00"),

        "review_count_and_score_bounds":
            (
                satisfaction["reviewed_orders"]
                <= satisfaction["total_orders"]
            ).all()
            and satisfaction[
                "average_review_score"
            ].dropna().between(1, 5).all(),

        "catalogue_product_reconciliation":
            int(
                catalogue[
                    "catalogue_products"
                ].sum()
            ) == 32951
            and (
                catalogue[
                    "products_with_delivered_sales"
                ]
                + catalogue[
                    "products_without_delivered_sales"
                ]
                == catalogue["catalogue_products"]
            ).all(),

        "freight_report_reconciliation":
            decimal_sum(
                freight["total_freight_value"]
            ) == total_freight,

        "monthly_category_sales_reconciliation":
            decimal_sum(
                monthly["merchandise_value"]
            ) == comparable_sales,

        "category_coverage_reconciliation":
            category_set == set(
                contribution["category"]
            )
            == set(pareto["category"])
            == set(satisfaction["category"])
            == set(freight["category"])
            == set(risk["category"])
    }

    validation = pd.DataFrame([
        {
            "validation_check": name,
            "status": "PASS" if passed else "FAIL"
        }
        for name, passed in checks.items()
    ])

    validation.to_csv(
        CATEGORY_REPORT_DIR /
        "product_category_validation.csv",
        index=False
    )

    print("\n" + "=" * 75)
    print("PRODUCT CATEGORY VALIDATION")
    print("=" * 75)

    print(validation.to_string(index=False))

    passed_count = int(
        validation["status"].eq("PASS").sum()
    )

    print(
        f"\nValidation checks passed: "
        f"{passed_count}/{len(validation)}"
    )

    if not all(checks.values()):
        raise ValueError(
            "Product category validation failed."
        )

    return validation


def run_product_category_analytics():
    """Execute product category SQL queries."""

    start_time = perf_counter()

    print("=" * 75)
    print("VELTRIX AI - PRODUCT CATEGORY ANALYTICS")
    print("=" * 75)

    queries = load_queries(SQL_FILE)

    print(f"Expected queries: {len(QUERY_NAMES)}")
    print(f"Detected queries: {len(queries)}")

    if len(queries) != len(QUERY_NAMES):
        raise ValueError(
            f"Expected {len(QUERY_NAMES)} queries, "
            f"but detected {len(queries)}."
        )

    engine = get_engine()

    results = {}
    execution_summary = []

    try:

        with engine.connect() as connection:

            for number, (name, query) in enumerate(
                zip(QUERY_NAMES, queries),
                start=1
            ):

                query_start = perf_counter()

                print("\n" + "-" * 75)

                print(
                    f"{number}. "
                    f"{name.replace('_', ' ').upper()}"
                )

                print("-" * 75)

                df = pd.read_sql_query(
                    text(query),
                    connection,
                    coerce_float=False
                )

                results[name] = df

                report_path = (
                    CATEGORY_REPORT_DIR /
                    f"{name}.csv"
                )

                df.to_csv(
                    report_path,
                    index=False
                )

                duration = round(
                    perf_counter() - query_start,
                    4
                )

                print(
                    df.head(20).to_string(index=False)
                )

                if len(df) > 20:
                    print(
                        f"\nShowing first 20 "
                        f"of {len(df)} rows."
                    )

                print(
                    f"\n[SUCCESS] Report: "
                    f"{report_path.name}"
                )

                print(f"Result rows: {len(df)}")

                print(
                    f"Execution time: "
                    f"{duration} seconds"
                )

                execution_summary.append({
                    "query_name": name,
                    "result_rows": len(df),
                    "result_columns": len(df.columns),
                    "duration_seconds": duration,
                    "status": "PASS"
                })

        validation = validate_results(results)

        summary = pd.DataFrame(
            execution_summary
        )

        summary.to_csv(
            CATEGORY_REPORT_DIR /
            "product_category_summary.csv",
            index=False
        )

        total_duration = round(
            perf_counter() - start_time,
            2
        )

        print("\n" + "=" * 75)
        print("PRODUCT CATEGORY ANALYTICS SUMMARY")
        print("=" * 75)

        print(summary.to_string(index=False))

        print(
            f"\nQueries executed: {len(summary)}"
        )

        print(
            f"Validation checks: "
            f"{len(validation)}/{len(validation)}"
        )

        print(
            f"Total execution time: "
            f"{total_duration} seconds"
        )

        print(
            f"Reports directory: "
            f"{CATEGORY_REPORT_DIR}"
        )

        print(
            "\n[SUCCESS] Product category "
            "analytics completed."
        )

    finally:

        engine.dispose()


if __name__ == "__main__":

    try:

        run_product_category_analytics()

    except Exception as error:

        print(f"[ERROR] {error}")

        raise SystemExit(1)
