
from pathlib import Path

from sqlalchemy import inspect, text

from database import get_engine

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_FILE = BASE_DIR / "sql" / "schema.sql"


def create_schema():
    """Create all Veltrix AI relational database tables."""

    if not SCHEMA_FILE.exists():
        raise FileNotFoundError(
            f"Schema file not found: {SCHEMA_FILE}"
        )

    engine = get_engine()

    sql_content = SCHEMA_FILE.read_text(
        encoding="utf-8-sig"
    )

    # Remove SQL comments
    sql_content = "\n".join(
        line for line in sql_content.splitlines()
        if not line.strip().startswith("--")
    )

    statements = [
        statement.strip()
        for statement in sql_content.split(";")
        if statement.strip()
    ]

    print("=" * 65)
    print("VELTRIX AI - DATABASE SCHEMA CREATION")
    print("=" * 65)

    try:

        with engine.begin() as connection:

            for statement in statements:
                connection.execute(text(statement))

                if statement.upper().startswith(
                    "CREATE TABLE"
                ):
                    table_name = statement.split()[5]
                    print(
                        f"[SUCCESS] Table ready: {table_name}"
                    )

        inspector = inspect(engine)
        tables = sorted(inspector.get_table_names())

        expected_tables = {
            "categories",
            "customers",
            "sellers",
            "products",
            "orders",
            "order_items",
            "payments",
            "reviews",
            "geolocation"
        }

        missing_tables = expected_tables - set(tables)

        if missing_tables:
            raise RuntimeError(
                f"Missing tables: {missing_tables}"
            )

        print("\nDATABASE TABLE SUMMARY")
        print("-" * 65)

        total_foreign_keys = 0

        for table in tables:

            columns = inspector.get_columns(table)

            primary_key = inspector.get_pk_constraint(
                table
            ).get("constrained_columns", [])

            foreign_keys = inspector.get_foreign_keys(
                table
            )

            total_foreign_keys += len(foreign_keys)

            print(f"\nTable: {table}")
            print(f"  Columns: {len(columns)}")
            print(f"  Primary key: {primary_key}")
            print(f"  Foreign keys: {len(foreign_keys)}")

        print("\n" + "=" * 65)
        print(f"Total tables: {len(tables)}")
        print(f"Total foreign keys: {total_foreign_keys}")
        print("[SUCCESS] Database schema created.")
        print("=" * 65)

    finally:
        engine.dispose()


if __name__ == "__main__":

    try:
        create_schema()

    except Exception as error:
        print(f"[ERROR] {error}")
        raise SystemExit(1)
