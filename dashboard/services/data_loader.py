"""Reusable data loading services for Veltrix AI."""

from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports"
MODELS = ROOT / "models"
ASSETS = ROOT / "assets"


@st.cache_data(show_spinner=False, ttl=300)
def load_report(filename: str, folder: str | None = None) -> pd.DataFrame:
    """Load an existing CSV analytics report."""

    directory = REPORTS / folder if folder else REPORTS

    if not directory.exists():
        raise FileNotFoundError(f"Report directory not found: {directory}")

    matches = sorted(directory.rglob(filename))

    if not matches:
        raise FileNotFoundError(f"Report not found: {filename}")

    if len(matches) > 1:
        raise ValueError(
            f"Multiple reports found for {filename}. Specify the report folder."
        )

    return pd.read_csv(matches[0], low_memory=False)


def format_currency(value: float) -> str:
    """Format Brazilian real currency."""

    if abs(value) >= 1_000_000:
        return f"R$ {value / 1_000_000:,.2f}M"

    if abs(value) >= 1_000:
        return f"R$ {value / 1_000:,.2f}K"

    return f"R$ {value:,.2f}"


def format_number(value: float) -> str:
    """Format numeric business indicators."""

    return f"{value:,.0f}"


def format_percentage(value: float) -> str:
    """Format values already expressed as percentages."""

    return f"{value:.2f}%"
