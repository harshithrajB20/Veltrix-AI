
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# Load environment variables
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME", "veltrix_ai")


def create_database():
    """Create the Veltrix AI MySQL database."""

    if not DB_USER or DB_PASSWORD is None:
        raise ValueError("Database credentials are missing.")

    if not DB_NAME.isidentifier():
        raise ValueError("Invalid database name.")

    connection_url = URL.create(
        drivername="mysql+pymysql",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )

    engine = create_engine(
        connection_url,
        pool_pre_ping=True
    )

    try:
        with engine.connect() as connection:
            connection.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                    "CHARACTER SET utf8mb4 "
                    "COLLATE utf8mb4_unicode_ci"
                )
            )
            connection.commit()

        print("[SUCCESS] MySQL connection established.")
        print(f"[SUCCESS] Database '{DB_NAME}' is ready.")

    finally:
        engine.dispose()


def get_engine():
    """Return the Veltrix AI database engine."""

    connection_url = URL.create(
        drivername="mysql+pymysql",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME
    )

    return create_engine(
        connection_url,
        pool_pre_ping=True
    )


def test_connection():
    """Verify database connectivity."""

    engine = get_engine()

    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT DATABASE(), VERSION()")
            ).fetchone()

            print(f"Database: {result[0]}")
            print(f"MySQL Version: {result[1]}")
            print("[SUCCESS] Database connection verified.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    print("=" * 50)
    print("VELTRIX AI - DATABASE INITIALIZATION")
    print("=" * 50)

    try:
        create_database()
        test_connection()

    except Exception as error:
        print(f"[ERROR] {error}")
        raise SystemExit(1)
