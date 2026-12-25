"""Veltrix AI - Detailed data profiling module."""

import pandas as pd

from src.data_ingestion import BASE_DIR, load_datasets


def profile_datasets(datasets):
    """Generate column-level data quality statistics."""

    records = []

    for name, df in datasets.items():
        for column in df.columns:
            series = df[column]

            records.append(
                {
                    "dataset": name,
                    "column": column,
                    "data_type": str(series.dtype),
                    "total_rows": len(series),
                    "non_null_values": int(series.notna().sum()),
                    "missing_values": int(series.isna().sum()),
                    "missing_percentage": round(series.isna().mean() * 100, 2),
                    "unique_values": int(series.nunique()),
                }
            )

    return pd.DataFrame(records)


def main():
    """Execute detailed data profiling."""

    datasets = load_datasets()
    profile = profile_datasets(datasets)

    report_dir = BASE_DIR / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    report_path = report_dir / "column_quality_report.csv"

    profile.to_csv(report_path, index=False)

    print("\n" + "=" * 70)
    print("VELTRIX AI - COLUMN LEVEL DATA PROFILING")
    print("=" * 70)

    missing = profile[profile["missing_values"] > 0].sort_values(
        "missing_percentage", ascending=False
    )

    print("\nColumns containing missing values:\n")

    print(
        missing[
            [
                "dataset",
                "column",
                "missing_values",
                "missing_percentage",
            ]
        ].to_string(index=False)
    )

    print(f"\nTotal columns analyzed: {len(profile)}")
    print(f"Columns with missing values: {len(missing)}")

    print("\nORDER STATUS DISTRIBUTION")
    print(datasets["orders"]["order_status"].value_counts())

    print("\nREVIEW SCORE DISTRIBUTION")
    print(datasets["reviews"]["review_score"].value_counts().sort_index())

    print(f"\nReport saved to: {report_path}")
    print("Data profiling completed successfully.")


if __name__ == "__main__":
    main()
