"""
Veltrix AI - Data Preprocessing Pipeline.

Cleans and transforms the Olist e-commerce datasets
without modifying the original source files.
"""

import pandas as pd

from src.data_ingestion import BASE_DIR, load_datasets

PROCESSED_DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"


def convert_dates(df, columns):
    """Convert specified columns to datetime."""

    df = df.copy()

    for column in columns:
        df[column] = pd.to_datetime(df[column], errors="raise")

    return df


def clean_zip_codes(df, column):
    """Preserve Brazilian five-digit ZIP prefixes."""

    df = df.copy()

    df[column] = df[column].astype("string").str.strip().str.zfill(5)

    return df


def clean_customers(df):
    """Clean customer information."""

    df = clean_zip_codes(df, "customer_zip_code_prefix")

    return df


def clean_geolocation(df):
    """Remove exact duplicate geographic records."""

    df = df.drop_duplicates().reset_index(drop=True)

    df = clean_zip_codes(df, "geolocation_zip_code_prefix")

    return df


def clean_orders(df):
    """Convert order timestamps."""

    date_columns = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]

    df = convert_dates(df, date_columns)

    return df


def clean_order_items(df):
    """Clean order item information."""

    df = convert_dates(df, ["shipping_limit_date"])

    return df


def clean_payments(df):
    """Preserve payment transaction information."""

    return df.copy()


def clean_reviews(df):
    """Clean optional review text and timestamps."""

    df = df.copy()

    df["review_comment_title"] = df["review_comment_title"].fillna("")

    df["review_comment_message"] = df["review_comment_message"].fillna("")

    df = convert_dates(
        df,
        [
            "review_creation_date",
            "review_answer_timestamp",
        ],
    )

    return df


def clean_products(df):
    """Clean product categories and column names."""

    df = df.copy()

    df = df.rename(
        columns={
            "product_name_lenght": "product_name_length",
            "product_description_lenght": "product_description_length",
        }
    )

    df["product_category_name"] = df["product_category_name"].fillna("unknown")

    return df


def clean_sellers(df):
    """Clean seller information."""

    df = clean_zip_codes(df, "seller_zip_code_prefix")

    return df


def clean_categories(df):
    """Preserve category translation mappings."""

    return df.copy()


CLEANING_FUNCTIONS = {
    "customers": clean_customers,
    "geolocation": clean_geolocation,
    "orders": clean_orders,
    "order_items": clean_order_items,
    "payments": clean_payments,
    "reviews": clean_reviews,
    "products": clean_products,
    "sellers": clean_sellers,
    "categories": clean_categories,
}


def preprocess_datasets(datasets):
    """Apply dataset-specific cleaning functions."""

    cleaned_datasets = {}
    report = []

    print("\n" + "=" * 70)
    print("VELTRIX AI - DATA PREPROCESSING")
    print("=" * 70)

    for name, df in datasets.items():
        original_rows = len(df)

        missing_before = int(df.isna().sum().sum())

        duplicates_before = int(df.duplicated().sum())

        cleaned_df = CLEANING_FUNCTIONS[name](df)

        cleaned_datasets[name] = cleaned_df

        report.append(
            {
                "dataset": name,
                "original_rows": original_rows,
                "cleaned_rows": len(cleaned_df),
                "rows_removed": original_rows - len(cleaned_df),
                "missing_before": missing_before,
                "missing_after": int(cleaned_df.isna().sum().sum()),
                "duplicates_before": duplicates_before,
                "duplicates_after": int(cleaned_df.duplicated().sum()),
            }
        )

        print(f"[CLEANED] {name:<15} {original_rows:>10,} -> {len(cleaned_df):>10,}")

    return cleaned_datasets, pd.DataFrame(report)


def save_datasets(datasets):
    """Export cleaned datasets as CSV files."""

    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

    for name, df in datasets.items():
        file_path = PROCESSED_DATA_DIR / f"{name}.csv"

        df.to_csv(file_path, index=False)

        print(f"[SAVED] {file_path.name}")


def main():
    """Execute the complete preprocessing pipeline."""

    datasets = load_datasets()

    cleaned_datasets, report = preprocess_datasets(datasets)

    save_datasets(cleaned_datasets)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORT_DIR / "preprocessing_report.csv"

    report.to_csv(report_path, index=False)

    print("\n" + "=" * 70)
    print("PREPROCESSING SUMMARY")
    print("=" * 70)

    print(report.to_string(index=False))

    print(f"\nOriginal records: {report['original_rows'].sum():,}")

    print(f"Cleaned records: {report['cleaned_rows'].sum():,}")

    print(f"Records removed: {report['rows_removed'].sum():,}")

    print(f"Missing values before: {report['missing_before'].sum():,}")

    print(f"Missing values after: {report['missing_after'].sum():,}")

    print(f"\nReport saved to: {report_path}")

    print("\nData preprocessing completed successfully.")


if __name__ == "__main__":
    main()
