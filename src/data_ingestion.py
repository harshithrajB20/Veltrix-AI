"""
Veltrix AI - Data Ingestion Module

Loads and validates the Olist e-commerce datasets.
"""

from pathlib import Path

import pandas as pd

# Project directory configuration
BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = BASE_DIR / "data" / "raw"


# Required datasets
DATASETS = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "categories": "product_category_name_translation.csv",
}


def load_datasets():
    """Load all required CSV datasets."""

    datasets = {}

    print("=" * 70)
    print("VELTRIX AI - DATA INGESTION PIPELINE")
    print("=" * 70)

    for name, filename in DATASETS.items():
        file_path = RAW_DATA_DIR / filename

        if not file_path.is_file():
            raise FileNotFoundError(f"Required dataset not found: {file_path}")

        df = pd.read_csv(file_path)

        if df.empty:
            raise ValueError(f"Dataset is empty: {filename}")

        datasets[name] = df

        print(f"[SUCCESS] {name:<15} Rows: {df.shape[0]:>10,} | Columns: {df.shape[1]}")

    return datasets


def generate_summary(datasets):
    """Generate an initial data quality summary."""

    summary = []

    for name, df in datasets.items():
        summary.append(
            {
                "dataset": name,
                "rows": len(df),
                "columns": len(df.columns),
                "missing_values": df.isna().sum().sum(),
                "duplicate_rows": df.duplicated().sum(),
                "memory_mb": round(df.memory_usage(deep=True).sum() / (1024**2), 2),
            }
        )

    return pd.DataFrame(summary)


def main():
    """Execute the data ingestion pipeline."""

    datasets = load_datasets()
    summary = generate_summary(datasets)

    # Generate permanent data quality report
    report_dir = BASE_DIR / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    report_path = report_dir / "data_quality_summary.csv"
    summary.to_csv(report_path, index=False)

    print("\n" + "=" * 70)
    print("DATA QUALITY SUMMARY")
    print("=" * 70)

    print(summary.to_string(index=False))

    print("\nTotal datasets:", len(datasets))
    print(f"Total records: {summary['rows'].sum():,}")
    print(f"Total memory: {summary['memory_mb'].sum():.2f} MB")

    print(f"\nReport saved to: {report_path}")
    print("\nData ingestion completed successfully.")


if __name__ == "__main__":
    main()
