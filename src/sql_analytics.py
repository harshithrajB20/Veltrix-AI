
"""
Veltrix AI - SQL Analytics Engine

Executes analytical SQL queries and exports
business intelligence reports.
"""

from pathlib import Path
from time import perf_counter

import pandas as pd
from sqlalchemy import text

from database import get_engine


BASE_DIR = Path(__file__).resolve().parents[1]

SQL_DIR = BASE_DIR / "sql" / "analytics"

REPORT_DIR = BASE_DIR / "reports" / "analytics"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


QUERY_NAMES = [
    "business_overview",
    "financial_performance",
    "payment_performance",
    "order_status_distribution",
    "order_fulfilment_kpis",
    "delivery_performance",
    "customer_satisfaction",
    "dataset_coverage",
]


def load_queries(file_path):
    """Load SQL statements from an analytics file."""

    if not file_path.is_file():
        raise FileNotFoundError(
            f"SQL file not found: {file_path}"
        )

    content = file_path.read_text(
        encoding="utf-8-sig"
    )

    lines = [
        line for line in content.splitlines()
        if not line.strip().startswith("--")
    ]

    cleaned_sql = "\n".join(lines)

    queries = [
        query.strip()
        for query in cleaned_sql.split(";")
        if query.strip()
    ]

    return [
        query for query in queries
        if not query.upper().startswith("USE ")
    ]


def run_executive_analytics():
    """Execute executive business KPI queries."""

    start_time = perf_counter()

    print("=" * 70)
    print("VELTRIX AI - EXECUTIVE BUSINESS ANALYTICS")
    print("=" * 70)

    sql_file = SQL_DIR / "01_executive_kpis.sql"

    queries = load_queries(sql_file)

    if len(queries) != len(QUERY_NAMES):
        raise ValueError(
            "SQL query count does not match report names."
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

                print("\n" + "-" * 70)
                print(
                    f"{number}. "
                    f"{name.replace('_', ' ').upper()}"
                )
                print("-" * 70)

                df = pd.read_sql_query(
                    text(query),
                    connection,
                    coerce_float=False
                )

                report_path = (
                    REPORT_DIR / f"{name}.csv"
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
            REPORT_DIR /
            "executive_analytics_summary.csv",
            index=False
        )

        total_duration = round(
            perf_counter() - start_time,
            2
        )

        print("\n" + "=" * 70)
        print("EXECUTIVE ANALYTICS SUMMARY")
        print("=" * 70)

        print(summary.to_string(index=False))

        print(f"\nQueries executed: {len(summary)}")

        print(
            f"Total execution time: "
            f"{total_duration} seconds"
        )

        print(f"Reports directory: {REPORT_DIR}")

        print(
            "\n[SUCCESS] Executive analytics completed."
        )

    finally:

        engine.dispose()


if __name__ == "__main__":

    try:

        run_executive_analytics()

    except Exception as error:

        print(f"[ERROR] {error}")

        raise SystemExit(1)
