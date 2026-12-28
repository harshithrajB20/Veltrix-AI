
"""
Veltrix AI - Monthly Sales and Growth Analytics

Analyzes monthly marketplace performance,
sales growth, seasonality and order values.
"""

from time import perf_counter

import pandas as pd
from sqlalchemy import text

from database import get_engine
from sql_analytics import load_queries, SQL_DIR, REPORT_DIR


SQL_FILE = SQL_DIR / "02_monthly_sales.sql"

MONTHLY_REPORT_DIR = REPORT_DIR / "monthly_sales"

MONTHLY_REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


QUERY_NAMES = [
    "monthly_sales_performance",
    "month_over_month_growth",
    "year_over_year_growth",
    "monthly_average_order_value",
    "cumulative_sales",
    "rolling_three_month_average",
    "monthly_sales_ranking",
    "seasonal_purchasing_patterns",
]


def run_monthly_sales_analytics():
    """Execute monthly sales analytics queries."""

    start_time = perf_counter()

    print("=" * 75)
    print("VELTRIX AI - MONTHLY SALES AND GROWTH ANALYTICS")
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

                report_path = (
                    MONTHLY_REPORT_DIR / f"{name}.csv"
                )

                df.to_csv(
                    report_path,
                    index=False
                )

                duration = round(
                    perf_counter() - query_start,
                    4
                )

                print(df.to_string(index=False))

                print(
                    f"\n[SUCCESS] Report: "
                    f"{report_path.name}"
                )

                print(
                    f"Result rows: {len(df)}"
                )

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

        summary = pd.DataFrame(
            execution_summary
        )

        summary.to_csv(
            MONTHLY_REPORT_DIR /
            "monthly_sales_summary.csv",
            index=False
        )

        total_duration = round(
            perf_counter() - start_time,
            2
        )

        print("\n" + "=" * 75)
        print("MONTHLY SALES ANALYTICS SUMMARY")
        print("=" * 75)

        print(summary.to_string(index=False))

        print(f"\nQueries executed: {len(summary)}")

        print(
            f"Total execution time: "
            f"{total_duration} seconds"
        )

        print(
            f"Reports directory: "
            f"{MONTHLY_REPORT_DIR}"
        )

        print(
            "\n[SUCCESS] Monthly sales "
            "analytics completed."
        )

    finally:

        engine.dispose()


if __name__ == "__main__":

    try:

        run_monthly_sales_analytics()

    except Exception as error:

        print(f"[ERROR] {error}")

        raise SystemExit(1)
