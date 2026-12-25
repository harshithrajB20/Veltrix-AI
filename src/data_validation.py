"""
Veltrix AI - Data Validation Module.

Validates schema, primary keys, foreign keys,
business rules and data integrity.
"""

import pandas as pd

from src.data_ingestion import BASE_DIR, DATASETS

PROCESSED_DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REQUIRED_COLUMNS = {
    "customers": [
        "customer_id",
        "customer_unique_id",
        "customer_zip_code_prefix",
        "customer_city",
        "customer_state",
    ],
    "geolocation": [
        "geolocation_zip_code_prefix",
        "geolocation_lat",
        "geolocation_lng",
        "geolocation_city",
        "geolocation_state",
    ],
    "orders": [
        "order_id",
        "customer_id",
        "order_status",
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "order_items": [
        "order_id",
        "order_item_id",
        "product_id",
        "seller_id",
        "shipping_limit_date",
        "price",
        "freight_value",
    ],
    "payments": [
        "order_id",
        "payment_sequential",
        "payment_type",
        "payment_installments",
        "payment_value",
    ],
    "reviews": [
        "review_id",
        "order_id",
        "review_score",
        "review_comment_title",
        "review_comment_message",
        "review_creation_date",
        "review_answer_timestamp",
    ],
    "products": [
        "product_id",
        "product_category_name",
        "product_name_length",
        "product_description_length",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ],
    "sellers": [
        "seller_id",
        "seller_zip_code_prefix",
        "seller_city",
        "seller_state",
    ],
    "categories": [
        "product_category_name",
        "product_category_name_english",
    ],
}

PRIMARY_KEYS = {
    "customers": ["customer_id"],
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"],
    "products": ["product_id"],
    "sellers": ["seller_id"],
    "categories": ["product_category_name"],
}

RELATIONSHIPS = [
    ("orders", "customer_id", "customers", "customer_id"),
    ("order_items", "order_id", "orders", "order_id"),
    ("order_items", "product_id", "products", "product_id"),
    ("order_items", "seller_id", "sellers", "seller_id"),
    ("payments", "order_id", "orders", "order_id"),
    ("reviews", "order_id", "orders", "order_id"),
]

ZIP_COLUMNS = {
    "customers": "customer_zip_code_prefix",
    "geolocation": "geolocation_zip_code_prefix",
    "sellers": "seller_zip_code_prefix",
}


def load_processed_datasets():
    """Load cleaned CSV datasets."""

    datasets = {}

    for name in DATASETS:
        path = PROCESSED_DATA_DIR / f"{name}.csv"

        if not path.is_file():
            raise FileNotFoundError(f"Processed dataset missing: {path}")

        dtype = {}

        if name in ZIP_COLUMNS:
            dtype[ZIP_COLUMNS[name]] = "string"

        df = pd.read_csv(path, dtype=dtype)

        if df.empty:
            raise ValueError(f"Empty dataset: {name}")

        datasets[name] = df

    return datasets


def add_result(results, check, dataset, issues):
    """Record the outcome of a validation check."""

    issues = int(issues)

    results.append(
        {
            "check": check,
            "dataset": dataset,
            "issues": issues,
            "status": "PASS" if issues == 0 else "FAIL",
        }
    )


def validate_schema(datasets, results):
    """Check that required columns exist."""

    for name, columns in REQUIRED_COLUMNS.items():
        missing = set(columns) - set(datasets[name].columns)

        add_result(
            results,
            "Required columns",
            name,
            len(missing),
        )

        if missing:
            print(f"{name}: Missing columns {missing}")


def validate_primary_keys(datasets, results):
    """Check primary key uniqueness and null values."""

    for name, keys in PRIMARY_KEYS.items():
        df = datasets[name]

        null_keys = df[keys].isna().any(axis=1).sum()
        duplicate_keys = df.duplicated(subset=keys).sum()

        add_result(results, "Null primary keys", name, null_keys)

        add_result(results, "Duplicate primary keys", name, duplicate_keys)


def validate_foreign_keys(datasets, results):
    """Detect orphan records and missing foreign keys."""

    for child, child_key, parent, parent_key in RELATIONSHIPS:
        child_values = datasets[child][child_key]
        parent_values = datasets[parent][parent_key].dropna()

        invalid = child_values.isna() | ~child_values.isin(parent_values)

        add_result(
            results,
            f"Foreign key: {child_key} -> {parent}",
            child,
            invalid.sum(),
        )


def validate_business_rules(datasets, results):
    """Validate numeric ranges and business constraints."""

    rules = [
        ("order_items", "price", 0, None),
        ("order_items", "freight_value", 0, None),
        ("payments", "payment_value", 0, None),
        ("payments", "payment_installments", 0, None),
        ("reviews", "review_score", 1, 5),
        ("geolocation", "geolocation_lat", -90, 90),
        ("geolocation", "geolocation_lng", -180, 180),
    ]

    for name, column, minimum, maximum in rules:
        values = pd.to_numeric(datasets[name][column], errors="coerce")

        invalid = values.isna() | (values < minimum)

        if maximum is not None:
            invalid = invalid | (values > maximum)

        add_result(
            results,
            f"Valid range: {column}",
            name,
            invalid.sum(),
        )

    for name, column in ZIP_COLUMNS.items():
        valid = (
            datasets[name][column].astype("string").str.fullmatch(r"\d{5}", na=False)
        )

        add_result(
            results,
            "Valid ZIP prefix",
            name,
            (~valid).sum(),
        )


def validate_duplicates(datasets, results):
    """Check for remaining exact duplicate rows."""

    for name, df in datasets.items():
        add_result(
            results,
            "Exact duplicate rows",
            name,
            df.duplicated().sum(),
        )


def run_validation(datasets):
    """Execute all validation checks."""

    results = []

    validate_schema(datasets, results)

    # Stop dependent checks if required columns are missing.
    if any(row["status"] == "FAIL" for row in results):
        return pd.DataFrame(results)

    validate_primary_keys(datasets, results)
    validate_foreign_keys(datasets, results)
    validate_business_rules(datasets, results)
    validate_duplicates(datasets, results)

    return pd.DataFrame(results)


def main():
    """Execute validation and export the report."""

    print("=" * 70)
    print("VELTRIX AI - DATA VALIDATION")
    print("=" * 70)

    datasets = load_processed_datasets()
    report = run_validation(datasets)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORT_DIR / "validation_report.csv"
    report.to_csv(report_path, index=False)

    passed = (report["status"] == "PASS").sum()
    failed = (report["status"] == "FAIL").sum()

    print(report.to_string(index=False))

    print("\n" + "=" * 70)
    print("VALIDATION SUMMARY")
    print("=" * 70)

    print(f"Total checks: {len(report)}")
    print(f"Passed checks: {passed}")
    print(f"Failed checks: {failed}")
    print(f"Success rate: {passed / len(report) * 100:.2f}%")

    print(f"\nReport saved to: {report_path}")

    if failed:
        print("\nValidation issues require investigation.")
        raise SystemExit(1)

    print("\nAll data validation checks passed.")


if __name__ == "__main__":
    main()
