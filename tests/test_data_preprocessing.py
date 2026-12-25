"""Unit tests for Veltrix AI data preprocessing."""

import pandas as pd

from src.data_preprocessing import (
    clean_geolocation,
    clean_orders,
    clean_payments,
    clean_products,
    clean_reviews,
    clean_zip_codes,
    convert_dates,
)


def test_zip_code_padding():
    df = pd.DataFrame({"zip": [123, 12345]})
    result = clean_zip_codes(df, "zip")

    assert result["zip"].tolist() == ["00123", "12345"]


def test_zip_code_preservation():
    df = pd.DataFrame({"zip": ["00123"]})
    result = clean_zip_codes(df, "zip")

    assert result["zip"].iloc[0] == "00123"


def test_geolocation_duplicate_removal():
    df = pd.DataFrame(
        {
            "geolocation_zip_code_prefix": [123, 123, 456],
            "geolocation_lat": [-23.5, -23.5, -22.1],
            "geolocation_lng": [-46.6, -46.6, -45.2],
        }
    )

    result = clean_geolocation(df)

    assert len(result) == 2
    assert result.duplicated().sum() == 0


def test_date_conversion():
    df = pd.DataFrame({"date": ["2018-01-01", "2018-02-01"]})

    result = convert_dates(df, ["date"])

    assert pd.api.types.is_datetime64_any_dtype(result["date"])


def test_missing_date_preservation():
    df = pd.DataFrame({"date": ["2018-01-01", None]})

    result = convert_dates(df, ["date"])

    assert result["date"].isna().sum() == 1


def test_order_date_conversion():
    columns = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]

    df = pd.DataFrame({column: ["2018-01-01"] for column in columns})

    result = clean_orders(df)

    for column in columns:
        assert pd.api.types.is_datetime64_any_dtype(result[column])


def test_review_missing_text():
    df = pd.DataFrame(
        {
            "review_comment_title": [None],
            "review_comment_message": [None],
            "review_creation_date": ["2018-01-01"],
            "review_answer_timestamp": ["2018-01-02"],
        }
    )

    result = clean_reviews(df)

    assert result["review_comment_title"].iloc[0] == ""
    assert result["review_comment_message"].iloc[0] == ""


def test_product_unknown_category():
    df = pd.DataFrame({"product_category_name": [None, "electronics"]})

    result = clean_products(df)

    assert result["product_category_name"].tolist() == ["unknown", "electronics"]


def test_product_column_renaming():
    df = pd.DataFrame(
        {
            "product_category_name": ["electronics"],
            "product_name_lenght": [20],
            "product_description_lenght": [100],
        }
    )

    result = clean_products(df)

    assert "product_name_length" in result.columns
    assert "product_description_length" in result.columns
    assert "product_name_lenght" not in result.columns


def test_product_numeric_missing_preservation():
    df = pd.DataFrame(
        {
            "product_category_name": ["electronics"],
            "product_weight_g": [None],
        }
    )

    result = clean_products(df)

    assert result["product_weight_g"].isna().sum() == 1


def test_original_data_not_modified():
    df = pd.DataFrame({"product_category_name": [None]})

    clean_products(df)

    assert df["product_category_name"].isna().sum() == 1


def test_payment_records_preserved():
    df = pd.DataFrame({"payment_value": [100.0, 200.0, 300.0]})

    result = clean_payments(df)

    pd.testing.assert_frame_equal(df, result)
    assert result is not df
