
import time
from pathlib import Path

import pandas as pd
from sqlalchemy import inspect, text

from database import get_engine

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

BATCH_SIZE = 5000

IMPORT_ORDER = [
    "categories",
    "customers",
    "sellers",
    "products",
    "orders",
    "order_items",
    "payments",
    "reviews",
    "geolocation"
]

EXPECTED_ROWS = {
    "categories": 74,
    "customers": 99441,
    "sellers": 3095,
    "products": 32951,
    "orders": 99441,
    "order_items": 112650,
    "payments": 103886,
    "reviews": 99224,
    "geolocation": 738332
}

DATE_COLUMNS = {
    "orders": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date"
    ],
    "order_items": [
        "shipping_limit_date"
    ],
    "reviews": [
        "review_creation_date",
        "review_answer_timestamp"
    ]
}

ADDITIONAL_CATEGORIES = [
    {
        "product_category_name": "unknown",
        "product_category_name_english": "unknown"
    },
    {
        "product_category_name": "pc_gamer",
        "product_category_name_english": "gaming_pc"
    },
    {
        "product_category_name":
            "portateis_cozinha_e_preparadores_de_alimentos",
        "product_category_name_english":
            "portable_kitchen_and_food_preparation"
    }
]


def prepare_dataset(table_name):
    """Load and prepare a dataset for MySQL."""

    file_path = DATA_DIR / f"{table_name}.csv"

    if not file_path.exists():
        raise FileNotFoundError(file_path)

    df = pd.read_csv(
        file_path,
        low_memory=False
    )

    # Add missing category mappings
    if table_name == "categories":

        additional = pd.DataFrame(
            ADDITIONAL_CATEGORIES
        )

        df = pd.concat(
            [df, additional],
            ignore_index=True
        )

        df = df.drop_duplicates(
            subset=["product_category_name"]
        )

    # Convert timestamps without silently discarding
    # invalid date values
    for column in DATE_COLUMNS.get(table_name, []):

        df[column] = pd.to_datetime(
            df[column],
            errors="raise"
        )

    # Convert nullable integer columns
    if table_name == "products":

        integer_columns = [
            "product_name_length",
            "product_description_length",
            "product_photos_qty"
        ]

        for column in integer_columns:
            df[column] = df[column].astype("Int64")

    expected = EXPECTED_ROWS[table_name]

    if len(df) != expected:
        raise ValueError(
            f"{table_name}: Expected {expected:,} "
            f"rows, found {len(df):,}"
        )

    return df


def get_row_count(connection, table_name):
    """Return the number of records in a table."""

    return connection.execute(
        text(f"SELECT COUNT(*) FROM `{table_name}`")
    ).scalar_one()


def validate_empty_database(connection):
    """Prevent duplicate imports into existing tables."""

    populated_tables = []

    for table in IMPORT_ORDER:

        count = get_row_count(connection, table)

        if count > 0:
            populated_tables.append(
                f"{table}: {count:,}"
            )

    if populated_tables:
        raise RuntimeError(
            "Database already contains records. "
            "Import stopped to prevent duplicates.\n"
            + "\n".join(populated_tables)
        )


def ingest_data():
    """Import all datasets in a single transaction."""

    engine = get_engine()

    report_records = []
    start_time = time.perf_counter()

    print("=" * 70)
    print("VELTRIX AI - MYSQL DATA INGESTION")
    print("=" * 70)

    print(f"Batch size: {BATCH_SIZE:,}")
    print(f"Total tables: {len(IMPORT_ORDER)}")

    try:

        existing_tables = set(
            inspect(engine).get_table_names()
        )

        missing_tables = (
            set(IMPORT_ORDER) - existing_tables
        )

        if missing_tables:
            raise RuntimeError(
                f"Missing tables: {missing_tables}"
            )

        with engine.begin() as connection:

            validate_empty_database(connection)

            for table_name in IMPORT_ORDER:

                table_start = time.perf_counter()

                print("\n" + "-" * 70)
                print(f"IMPORTING: {table_name.upper()}")

                df = prepare_dataset(table_name)

                total_rows = len(df)

                print(f"Records: {total_rows:,}")

                for start in range(
                    0, total_rows, BATCH_SIZE
                ):

                    end = min(
                        start + BATCH_SIZE,
                        total_rows
                    )

                    batch = df.iloc[start:end]

                    batch.to_sql(
                        name=table_name,
                        con=connection,
                        if_exists="append",
                        index=False,
                        method=None
                    )

                    if (
                        end == total_rows
                        or end % 50000 == 0
                    ):
                        percentage = (
                            end / total_rows * 100
                        )

                        print(
                            f"Progress: {end:,}/"
                            f"{total_rows:,} "
                            f"({percentage:.1f}%)"
                        )

                imported_rows = get_row_count(
                    connection,
                    table_name
                )

                if imported_rows != total_rows:
                    raise RuntimeError(
                        f"Row count mismatch: {table_name}"
                    )

                elapsed = round(
                    time.perf_counter() - table_start,
                    2
                )

                report_records.append({
                    "table_name": table_name,
                    "expected_rows": total_rows,
                    "imported_rows": imported_rows,
                    "difference":
                        imported_rows - total_rows,
                    "duration_seconds": elapsed,
                    "status": "PASS"
                })

                print(
                    f"[SUCCESS] {table_name}: "
                    f"{imported_rows:,} records"
                )

                print(f"Duration: {elapsed} seconds")

        # Transaction has successfully committed
        report = pd.DataFrame(report_records)

        report_path = (
            REPORT_DIR / "data_ingestion_report.csv"
        )

        report.to_csv(
            report_path,
            index=False
        )

        total_imported = int(
            report["imported_rows"].sum()
        )

        total_duration = round(
            time.perf_counter() - start_time,
            2
        )

        print("\n" + "=" * 70)
        print("DATA INGESTION SUMMARY")
        print("=" * 70)

        print(report.to_string(index=False))

        print(f"\nTotal tables: {len(report)}")
        print(f"Total imported: {total_imported:,}")
        print(f"Total duration: {total_duration} seconds")

        print(f"\nReport saved: {report_path}")

        print("[SUCCESS] Transaction committed.")
        print("[SUCCESS] Database ingestion completed.")

    finally:
        engine.dispose()


if __name__ == "__main__":

    try:
        ingest_data()

    except Exception as error:
        print(f"\n[ERROR] {error}")
        print("[ERROR] Ingestion did not finish normally.")
        raise SystemExit(1)
