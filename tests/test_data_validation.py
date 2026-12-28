"""Unit tests for Veltrix AI data validation."""

import pandas as pd

from src import data_validation as dv


def test_pass_result():
    results = []

    dv.add_result(results, "Test", "sample", 0)

    assert results[0]["status"] == "PASS"


def test_fail_result():
    results = []

    dv.add_result(results, "Test", "sample", 3)

    assert results[0]["status"] == "FAIL"
    assert results[0]["issues"] == 3


def test_missing_required_column(monkeypatch):
    monkeypatch.setattr(
        dv,
        "REQUIRED_COLUMNS",
        {"sample": ["id", "name"]},
    )

    datasets = {"sample": pd.DataFrame({"id": [1]})}

    results = []

    dv.validate_schema(datasets, results)

    assert results[0]["status"] == "FAIL"
    assert results[0]["issues"] == 1


def test_duplicate_primary_key(monkeypatch):
    monkeypatch.setattr(
        dv,
        "PRIMARY_KEYS",
        {"sample": ["id"]},
    )

    datasets = {"sample": pd.DataFrame({"id": [1, 1, 2]})}

    results = []

    dv.validate_primary_keys(datasets, results)

    assert results[1]["status"] == "FAIL"
    assert results[1]["issues"] == 1


def test_null_primary_key(monkeypatch):
    monkeypatch.setattr(
        dv,
        "PRIMARY_KEYS",
        {"sample": ["id"]},
    )

    datasets = {"sample": pd.DataFrame({"id": [1, None]})}

    results = []

    dv.validate_primary_keys(datasets, results)

    assert results[0]["status"] == "FAIL"
    assert results[0]["issues"] == 1


def test_valid_foreign_key(monkeypatch):
    monkeypatch.setattr(
        dv,
        "RELATIONSHIPS",
        [("orders", "customer_id", "customers", "id")],
    )

    datasets = {
        "orders": pd.DataFrame({"customer_id": [1, 2]}),
        "customers": pd.DataFrame({"id": [1, 2, 3]}),
    }

    results = []

    dv.validate_foreign_keys(datasets, results)

    assert results[0]["status"] == "PASS"


def test_orphan_foreign_key(monkeypatch):
    monkeypatch.setattr(
        dv,
        "RELATIONSHIPS",
        [("orders", "customer_id", "customers", "id")],
    )

    datasets = {
        "orders": pd.DataFrame({"customer_id": [1, 99]}),
        "customers": pd.DataFrame({"id": [1, 2]}),
    }

    results = []

    dv.validate_foreign_keys(datasets, results)

    assert results[0]["status"] == "FAIL"
    assert results[0]["issues"] == 1


def test_exact_duplicate_detection():
    datasets = {
        "sample": pd.DataFrame(
            {
                "id": [1, 1, 2],
                "value": [100, 100, 200],
            }
        )
    }

    results = []

    dv.validate_duplicates(datasets, results)

    assert results[0]["status"] == "FAIL"
    assert results[0]["issues"] == 1
