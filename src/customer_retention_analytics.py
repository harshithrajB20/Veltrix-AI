
"""
Veltrix AI - Customer Retention Analytics

Analyzes customer purchasing behavior,
retention, historical customer value,
cohorts and customer inactivity.
"""

from time import perf_counter

import pandas as pd
from sqlalchemy import text

from database import get_engine
from sql_analytics import (
    load_queries,
    SQL_DIR,
    REPORT_DIR
)


SQL_FILE = SQL_DIR / "03_customer_retention.sql"

CUSTOMER_REPORT_DIR = (
    REPORT_DIR / "customer_retention"
)

CUSTOMER_REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


QUERY_NAMES = [
    "customer_retention_overview",
    "purchase_frequency_distribution",
    "monthly_new_vs_returning_customers",
    "customer_spending_segmentation",
    "historical_customer_lifetime_value",
    "customer_cohort_retention",
    "purchase_interval_analysis",
    "high_value_customers",
    "customer_inactivity_analysis",
]


def create_cohort_matrix(cohort_df):
    """Convert cohort results into a retention matrix."""

    matrix = cohort_df.pivot(
        index="cohort_month",
        columns="month_number",
        values="retention_rate"
    )

    matrix = matrix.sort_index()

    matrix.columns = [
        f"Month_{int(column)}"
        for column in matrix.columns
    ]

    matrix.to_csv(
        CUSTOMER_REPORT_DIR /
        "customer_cohort_matrix.csv"
    )

    print("\n" + "=" * 75)
    print("CUSTOMER COHORT RETENTION MATRIX")
    print("=" * 75)

    print(matrix.to_string())

    print(
        "\n[SUCCESS] Cohort matrix generated."
    )


def validate_results(results):
    """Validate consistency across customer reports."""

    overview = results[
        "customer_retention_overview"
    ].iloc[0]

    frequency = results[
        "purchase_frequency_distribution"
    ]

    segments = results[
        "customer_spending_segmentation"
    ]

    inactivity = results[
        "customer_inactivity_analysis"
    ]

    lifetime = results[
        "historical_customer_lifetime_value"
    ]

    cohort = results[
        "customer_cohort_retention"
    ]

    intervals = results[
        "purchase_interval_analysis"
    ].iloc[0]

    total_customers = int(
        overview["total_customers"]
    )

    repeat_customers = int(
        overview["repeat_customers"]
    )

    one_time_customers = int(
        overview["one_time_customers"]
    )

    month_zero = cohort[
        cohort["month_number"] == 0
    ]

    expected_intervals = sum(
        (int(row.purchase_frequency) - 1)
        * int(row.customer_count)
        for row in frequency.itertuples()
    )

    checks = {
        "customer_type_reconciliation":
            one_time_customers
            + repeat_customers
            == total_customers,

        "frequency_reconciliation":
            int(frequency["customer_count"].sum())
            == total_customers,

        "spending_segment_reconciliation":
            int(segments["total_customers"].sum())
            == total_customers,

        "inactivity_reconciliation":
            int(inactivity["customer_count"].sum())
            == total_customers,

        "lifetime_customer_reconciliation":
            int(lifetime["customer_count"].sum())
            == total_customers,

        "repeat_customer_reconciliation":
            int(intervals["repeat_customers"])
            == repeat_customers,

        "purchase_interval_reconciliation":
            int(intervals["repeat_purchase_intervals"])
            == expected_intervals,

        "cohort_month_zero_retention":
            not month_zero.empty
            and month_zero["retention_rate"]
                .eq(100).all(),

        "cohort_retention_bounds":
            not cohort.empty
            and cohort["retention_rate"]
                .between(0, 100).all(),

        "cohort_customer_count_bounds":
            (
                cohort["retained_customers"]
                <= cohort["cohort_size"]
            ).all(),

        "repeat_rate_bounds":
            0 <= float(
                overview["repeat_purchase_rate"]
            ) <= 100
    }

    validation = pd.DataFrame([
        {
            "validation_check": name,
            "status": "PASS" if passed else "FAIL"
        }
        for name, passed in checks.items()
    ])

    validation.to_csv(
        CUSTOMER_REPORT_DIR /
        "customer_retention_validation.csv",
        index=False
    )

    print("\n" + "=" * 75)
    print("CUSTOMER RETENTION VALIDATION")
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
            "Customer retention validation failed."
        )

    return validation


def run_customer_retention_analytics():
    """Execute customer retention SQL queries."""

    start_time = perf_counter()

    print("=" * 75)
    print("VELTRIX AI - CUSTOMER RETENTION ANALYTICS")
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

    execution_summary = []
    results = {}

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
                    CUSTOMER_REPORT_DIR /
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

        create_cohort_matrix(
            results["customer_cohort_retention"]
        )

        validation = validate_results(results)

        summary = pd.DataFrame(
            execution_summary
        )

        summary.to_csv(
            CUSTOMER_REPORT_DIR /
            "customer_retention_summary.csv",
            index=False
        )

        total_duration = round(
            perf_counter() - start_time,
            2
        )

        print("\n" + "=" * 75)
        print("CUSTOMER RETENTION ANALYTICS SUMMARY")
        print("=" * 75)

        print(summary.to_string(index=False))

        print(f"\nQueries executed: {len(summary)}")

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
            f"{CUSTOMER_REPORT_DIR}"
        )

        print(
            "\n[SUCCESS] Customer retention "
            "analytics completed."
        )

    finally:

        engine.dispose()


if __name__ == "__main__":

    try:

        run_customer_retention_analytics()

    except Exception as error:

        print(f"[ERROR] {error}")

        raise SystemExit(1)
