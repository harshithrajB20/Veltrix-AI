"""Automated tests for the Veltrix AI ingestion pipeline."""

import pandas as pd
import pytest

from src import data_ingestion


def test_dataset_count():
    """Verify that nine datasets are configured."""
    assert len(data_ingestion.DATASETS) == 9


def test_load_valid_dataset(tmp_path, monkeypatch):
    """Verify successful CSV ingestion."""

    file_path = tmp_path / "sample.csv"

    pd.DataFrame(
        {
            "id": [1, 2, 3],
            "price": [100, 200, 300],
        }
    ).to_csv(file_path, index=False)

    monkeypatch.setattr(data_ingestion, "RAW_DATA_DIR", tmp_path)

    monkeypatch.setattr(
        data_ingestion,
        "DATASETS",
        {"sample": "sample.csv"},
    )

    datasets = data_ingestion.load_datasets()

    assert "sample" in datasets
    assert datasets["sample"].shape == (3, 2)


def test_missing_dataset(tmp_path, monkeypatch):
    """Verify that missing files raise an error."""

    monkeypatch.setattr(data_ingestion, "RAW_DATA_DIR", tmp_path)

    monkeypatch.setattr(
        data_ingestion,
        "DATASETS",
        {"missing": "missing.csv"},
    )

    with pytest.raises(FileNotFoundError):
        data_ingestion.load_datasets()


def test_empty_dataset(tmp_path, monkeypatch):
    """Verify that empty datasets are rejected."""

    file_path = tmp_path / "empty.csv"

    pd.DataFrame(columns=["id", "price"]).to_csv(file_path, index=False)

    monkeypatch.setattr(data_ingestion, "RAW_DATA_DIR", tmp_path)

    monkeypatch.setattr(
        data_ingestion,
        "DATASETS",
        {"empty": "empty.csv"},
    )

    with pytest.raises(ValueError):
        data_ingestion.load_datasets()


def test_summary_dimensions():
    """Verify row and column calculations."""

    datasets = {
        "sample": pd.DataFrame(
            {
                "id": [1, 2, 3],
                "price": [100, 200, 300],
            }
        )
    }

    summary = data_ingestion.generate_summary(datasets)

    assert summary.loc[0, "rows"] == 3
    assert summary.loc[0, "columns"] == 2


def test_missing_values_detection():
    """Verify missing value detection."""

    datasets = {
        "sample": pd.DataFrame(
            {
                "id": [1, 2, 3],
                "price": [100, None, 300],
            }
        )
    }

    summary = data_ingestion.generate_summary(datasets)

    assert summary.loc[0, "missing_values"] == 1


def test_duplicate_detection():
    """Verify duplicate row detection."""

    datasets = {
        "sample": pd.DataFrame(
            {
                "id": [1, 1, 2],
                "price": [100, 100, 200],
            }
        )
    }

    summary = data_ingestion.generate_summary(datasets)

    assert summary.loc[0, "duplicate_rows"] == 1


def test_memory_calculation():
    """Verify that memory usage is non-negative."""

    datasets = {
        "sample": pd.DataFrame(
            {
                "id": range(1000),
            }
        )
    }

    summary = data_ingestion.generate_summary(datasets)

    assert summary.loc[0, "memory_mb"] >= 0
