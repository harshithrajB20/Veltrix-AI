
"""
Veltrix AI - Database Validation Module

Validates MySQL database integrity, financial totals,
primary keys, foreign keys, NULL values and indexes.
"""

from pathlib import Path
from decimal import Decimal

import pandas as pd
from sqlalchemy import inspect, text

from database import get_engine


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

EXPECTED_SECONDARY_INDEXES = 18

EXPECTED_ROWS = {
    "categories": 74,
    "customers": 99441,
    "sellers": 3095,
    "products": 32951,
    "orders": 99441,
    "order_items": 112650,
    "payments": 103886,
    "reviews": 99224,
    "geolocation": 738332,
}

EXPECTED_PRIMARY_KEYS = {
    "categories": ["product_category_name"],
    "customers": ["customer_id"],
    "sellers": ["seller_id"],
    "products": ["product_id"],
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"],
    "reviews": ["review_row_id"],
    "geolocation": ["geolocation_id"],
}

RELATIONSHIPS = [
    ("orders", "customer_id", "customers", "customer_id"),
    ("order_items", "order_id", "orders", "order_id"),
    ("order_items", "product_id", "products", "product_id"),
    ("order_items", "seller_id", "sellers", "seller_id"),
    ("payments", "order_id", "orders", "order_id"),
    ("reviews", "order_id", "orders", "order_id"),
    (
        "products",
        "product_category_name",
        "categories",
        "product_category_name",
    ),
]


def record_result(results, check, expected, actual):
    """Record and display a validation result."""

    status = "PASS" if expected == actual else "FAIL"

    results.append({
        "validation_check": check,
        "expected": str(expected),
        "actual": str(actual),
        "status": status,
    })

    print(
        f"[{status}] {check} | "
        f"Expected: {expected} | Actual: {actual}"
    )


def validate_row_counts(connection, results):
    """Validate imported table row counts."""

    print("\n1. ROW COUNT VALIDATION")
    print("-" * 70)

    total = 0

    for table, expected in EXPECTED_ROWS.items():

        actual = connection.execute(
            text(f"SELECT COUNT(*) FROM `{table}`")
        ).scalar_one()

        total += actual

        record_result(
            results,
            f"{table} row count",
            expected,
            actual,
        )

    record_result(
        results,
        "Total database records",
        sum(EXPECTED_ROWS.values()),
        total,
    )


def validate_primary_keys(inspector, results):
    """Verify database primary key definitions."""

    print("\n2. PRIMARY KEY VALIDATION")
    print("-" * 70)

    for table, expected in EXPECTED_PRIMARY_KEYS.items():

        actual = inspector.get_pk_constraint(
            table
        ).get("constrained_columns", [])

        record_result(
            results,
            f"{table} primary key",
            expected,
            actual,
        )


def validate_foreign_keys(connection, inspector, results):
    """Verify foreign keys and detect orphan records."""

    print("\n3. FOREIGN KEY VALIDATION")
    print("-" * 70)

    for child, child_col, parent, parent_col in RELATIONSHIPS:

        foreign_keys = inspector.get_foreign_keys(child)

        exists = any(
            fk["constrained_columns"] == [child_col]
            and fk["referred_table"] == parent
            and fk["referred_columns"] == [parent_col]
            for fk in foreign_keys
        )

        record_result(
            results,
            f"{child}.{child_col} constraint",
            True,
            exists,
        )

        query = text(f"""
            SELECT COUNT(*)
            FROM `{child}` c
            LEFT JOIN `{parent}` p
                ON c.`{child_col}` = p.`{parent_col}`
            WHERE c.`{child_col}` IS NOT NULL
              AND p.`{parent_col}` IS NULL
        """)

        orphan_count = connection.execute(
            query
        ).scalar_one()

        record_result(
            results,
            f"{child}.{child_col} orphan records",
            0,
            orphan_count,
        )


def validate_financial_totals(connection, results):
    """Compare financial totals against processed CSV files."""

    print("\n4. FINANCIAL RECONCILIATION")
    print("-" * 70)

    financial_columns = {
        "order_items": ["price", "freight_value"],
        "payments": ["payment_value"],
    }

    for table, columns in financial_columns.items():

        df = pd.read_csv(
            DATA_DIR / f"{table}.csv",
            dtype={column: str for column in columns},
        )

        for column in columns:

            expected = sum(
                (
                    Decimal(value)
                    for value in df[column].dropna()
                ),
                Decimal("0.00"),
            ).quantize(Decimal("0.01"))

            actual = connection.execute(
                text(
                    f"SELECT SUM(`{column}`) "
                    f"FROM `{table}`"
                )
            ).scalar_one()

            actual = Decimal(str(actual)).quantize(
                Decimal("0.01")
            )

            record_result(
                results,
                f"{table}.{column} total",
                expected,
                actual,
            )


def validate_null_values(connection, results):
    """Verify that missing values are preserved."""

    print("\n5. NULL VALUE VALIDATION")
    print("-" * 70)

    for table in ["orders", "products", "reviews"]:

        df = pd.read_csv(
            DATA_DIR / f"{table}.csv",
            low_memory=False,
        )

        for column in df.columns:

            expected = int(df[column].isna().sum())

            actual = connection.execute(
                text(
                    f"SELECT COUNT(*) FROM `{table}` "
                    f"WHERE `{column}` IS NULL"
                )
            ).scalar_one()

            record_result(
                results,
                f"{table}.{column} null values",
                expected,
                actual,
            )


def generate_index_report(inspector, results):
    """Inspect and verify secondary index count."""

    print("\n6. DATABASE INDEX VERIFICATION")
    print("-" * 70)

    index_records = []

    for table in EXPECTED_ROWS:

        indexes = inspector.get_indexes(table)

        print(
            f"{table:<15} "
            f"Secondary indexes: {len(indexes)}"
        )

        for index in indexes:

            index_records.append({
                "table_name": table,
                "index_name": index["name"],
                "columns": ", ".join(
                    index["column_names"]
                ),
                "unique": index["unique"],
            })

    pd.DataFrame(index_records).to_csv(
        REPORT_DIR / "database_index_report.csv",
        index=False,
    )

    record_result(
        results,
        "Total secondary indexes",
        EXPECTED_SECONDARY_INDEXES,
        len(index_records),
    )


def validate_database():
    """Execute the complete database validation pipeline."""

    engine = get_engine()
    results = []

    print("=" * 70)
    print("VELTRIX AI - POST-IMPORT DATABASE VALIDATION")
    print("=" * 70)

    try:

        inspector = inspect(engine)

        with engine.connect() as connection:

            validate_row_counts(
                connection,
                results,
            )

            validate_primary_keys(
                inspector,
                results,
            )

            validate_foreign_keys(
                connection,
                inspector,
                results,
            )

            validate_financial_totals(
                connection,
                results,
            )

            validate_null_values(
                connection,
                results,
            )

            generate_index_report(
                inspector,
                results,
            )

        report = pd.DataFrame(results)

        report.to_csv(
            REPORT_DIR / "database_validation_report.csv",
            index=False,
        )

        passed = int(
            (report["status"] == "PASS").sum()
        )

        failed = int(
            (report["status"] == "FAIL").sum()
        )

        print("\n" + "=" * 70)
        print("DATABASE VALIDATION SUMMARY")
        print("=" * 70)

        print(f"Total checks: {len(report)}")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")

        print(
            f"Success rate: "
            f"{passed / len(report) * 100:.2f}%"
        )

        print("\nReports generated:")
        print(" - database_validation_report.csv")
        print(" - database_index_report.csv")

        if failed > 0:
            raise RuntimeError(
                "Database validation failed."
            )

        print("\n[SUCCESS] All database checks passed.")
        print("[SUCCESS] Database is ready for analytics.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        validate_database()

    except Exception as error:
        print(f"[ERROR] {error}")
        raise SystemExit(1)
