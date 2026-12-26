
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_datasets():
    """Load all processed datasets."""

    datasets = {}

    for file in sorted(DATA_DIR.glob("*.csv")):
        datasets[file.stem] = pd.read_csv(
            file,
            low_memory=False
        )

    return datasets


def validate_primary_key(df, table, columns):
    """Validate single or composite primary keys."""

    duplicates = int(
        df.duplicated(subset=columns).sum()
    )

    nulls = int(
        df[columns].isna().any(axis=1).sum()
    )

    status = (
        "PASS"
        if duplicates == 0 and nulls == 0
        else "FAIL"
    )

    print(
        f"[{status}] {table}: {columns} | "
        f"Duplicates: {duplicates:,} | "
        f"Null keys: {nulls:,}"
    )

    return {
        "validation_type": "PRIMARY KEY",
        "table": table,
        "columns": ", ".join(columns),
        "duplicate_keys": duplicates,
        "null_keys": nulls,
        "unmatched_records": 0,
        "status": status
    }


def validate_foreign_key(
    child_df,
    parent_df,
    child_table,
    parent_table,
    child_column,
    parent_column,
    optional=False
):
    """Check whether child keys exist in the parent table."""

    child_values = child_df[child_column]
    parent_values = parent_df[parent_column].dropna()

    nulls = int(child_values.isna().sum())

    unmatched_mask = (
        child_values.notna()
        & ~child_values.isin(parent_values)
    )

    unmatched = int(unmatched_mask.sum())

    if unmatched == 0 and (optional or nulls == 0):
        status = "PASS"
    elif optional:
        status = "WARNING"
    else:
        status = "FAIL"

    print(
        f"[{status}] "
        f"{child_table}.{child_column} -> "
        f"{parent_table}.{parent_column} | "
        f"Unmatched: {unmatched:,} | "
        f"Nulls: {nulls:,}"
    )

    if unmatched > 0:
        examples = (
            child_values[unmatched_mask]
            .drop_duplicates()
            .head(10)
            .tolist()
        )

        print(f"    Unmatched examples: {examples}")

    return {
        "validation_type": "FOREIGN KEY",
        "table": child_table,
        "columns": child_column,
        "reference_table": parent_table,
        "reference_column": parent_column,
        "duplicate_keys": 0,
        "null_keys": nulls,
        "unmatched_records": unmatched,
        "status": status
    }


def main():

    print("=" * 70)
    print("VELTRIX AI - RELATIONAL INTEGRITY VALIDATION")
    print("=" * 70)

    datasets = load_datasets()
    results = []

    primary_keys = {
        "categories": ["product_category_name"],
        "customers": ["customer_id"],
        "orders": ["order_id"],
        "order_items": ["order_id", "order_item_id"],
        "payments": ["order_id", "payment_sequential"],
        "products": ["product_id"],
        "sellers": ["seller_id"]
    }

    print("\nPRIMARY KEY VALIDATION")
    print("-" * 70)

    for table, columns in primary_keys.items():

        result = validate_primary_key(
            datasets[table],
            table,
            columns
        )

        results.append(result)

    print("\n[SURROGATE KEY] reviews: review_row_id")
    print("[SURROGATE KEY] geolocation: geolocation_id")

    relationships = [
        (
            "orders", "customers",
            "customer_id", "customer_id", False
        ),
        (
            "order_items", "orders",
            "order_id", "order_id", False
        ),
        (
            "order_items", "products",
            "product_id", "product_id", False
        ),
        (
            "order_items", "sellers",
            "seller_id", "seller_id", False
        ),
        (
            "payments", "orders",
            "order_id", "order_id", False
        ),
        (
            "reviews", "orders",
            "order_id", "order_id", False
        ),
        (
            "products", "categories",
            "product_category_name",
            "product_category_name", True
        )
    ]

    print("\nFOREIGN KEY VALIDATION")
    print("-" * 70)

    for child, parent, child_col, parent_col, optional in relationships:

        result = validate_foreign_key(
            datasets[child],
            datasets[parent],
            child,
            parent,
            child_col,
            parent_col,
            optional
        )

        results.append(result)

    report = pd.DataFrame(results)

    report_path = (
        REPORT_DIR / "relational_validation_report.csv"
    )

    report.to_csv(report_path, index=False)

    passed = int((report["status"] == "PASS").sum())
    warnings = int((report["status"] == "WARNING").sum())
    failed = int((report["status"] == "FAIL").sum())

    print("\n" + "=" * 70)
    print("RELATIONAL VALIDATION SUMMARY")
    print("=" * 70)

    print(f"Total checks: {len(report)}")
    print(f"Passed: {passed}")
    print(f"Warnings: {warnings}")
    print(f"Failed: {failed}")

    print(f"\nReport saved: {report_path}")

    if failed > 0:
        print("[ERROR] Resolve integrity issues before import.")
        raise SystemExit(1)

    if warnings > 0:
        print("[WARNING] Review optional relationships.")

    print("[SUCCESS] Required relationships validated.")


if __name__ == "__main__":
    main()
