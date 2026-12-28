
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


def inspect_datasets():
    """Inspect processed datasets before database integration."""

    schema_records = []
    summary_records = []

    csv_files = sorted(DATA_DIR.glob("*.csv"))

    if not csv_files:
        raise FileNotFoundError("No processed CSV files found.")

    print("=" * 65)
    print("VELTRIX AI - DATABASE SCHEMA INSPECTION")
    print("=" * 65)

    for file in csv_files:

        df = pd.read_csv(file, low_memory=False)
        table_name = file.stem

        print(f"\nTABLE: {table_name}")
        print("-" * 65)
        print(f"Rows: {len(df):,}")
        print(f"Columns: {len(df.columns)}")
        print(f"Duplicate rows: {df.duplicated().sum():,}")
        print(f"Missing values: {df.isna().sum().sum():,}")

        summary_records.append({
            "table_name": table_name,
            "rows": len(df),
            "columns": len(df.columns),
            "duplicate_rows": df.duplicated().sum(),
            "missing_values": df.isna().sum().sum()
        })

        for column in df.columns:

            unique_count = df[column].nunique()
            null_count = df[column].isna().sum()

            is_unique = (
                unique_count == len(df)
                and null_count == 0
                and len(df) > 0
            )

            max_length = None

            if (
                pd.api.types.is_object_dtype(df[column])
                or pd.api.types.is_string_dtype(df[column])
            ):
                lengths = df[column].dropna().astype(str).str.len()
                max_length = (
                    int(lengths.max()) if not lengths.empty else 0
                )

            schema_records.append({
                "table_name": table_name,
                "column_name": column,
                "data_type": str(df[column].dtype),
                "unique_values": unique_count,
                "null_values": null_count,
                "max_length": max_length,
                "candidate_primary_key": is_unique
            })

            print(
                f"{column:40} "
                f"{str(df[column].dtype):10} "
                f"Unique: {unique_count:,}"
            )

        candidate_keys = [
            col for col in df.columns
            if len(df) > 0
            and df[col].nunique() == len(df)
            and df[col].isna().sum() == 0
        ]

        print(f"Candidate primary keys: {candidate_keys}")

    schema_df = pd.DataFrame(schema_records)
    summary_df = pd.DataFrame(summary_records)

    schema_df.to_csv(
        REPORT_DIR / "database_schema_report.csv",
        index=False
    )

    summary_df.to_csv(
        REPORT_DIR / "database_table_summary.csv",
        index=False
    )

    print("\n" + "=" * 65)
    print("DATABASE INSPECTION SUMMARY")
    print("=" * 65)

    print(summary_df.to_string(index=False))

    print(f"\nTotal tables: {len(summary_df)}")
    print(f"Total records: {summary_df['rows'].sum():,}")

    print("\n[SUCCESS] Schema inspection completed.")
    print("[SUCCESS] Reports saved to reports/ directory.")


if __name__ == "__main__":
    inspect_datasets()
