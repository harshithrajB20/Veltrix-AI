"""Integration tests for the Veltrix AI Streamlit application."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]

PAGES = [
    "Executive Overview",
    "Sales & Revenue",
    "Customer & Retention",
    "Customer Segmentation",
    "Product & Seller",
    "Logistics & Delivery",
    "Geographic Intelligence",
    "Financial Intelligence",
    "Customer Satisfaction",
    "Sales Forecasting",
    "AI Delivery Risk",
    "AI Review Risk",
    "Business Recommendations",
    "Model Performance",
    "About Veltrix AI",
]


@pytest.fixture(scope="module")
def app():
    application = AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=120,
    )

    application.run()

    return application


def test_application_startup(app):
    assert len(app.exception) == 0
    assert len(app.error) == 0


def test_navigation_available(app):
    assert len(app.sidebar.radio) > 0


def test_all_navigation_pages(app):
    assert list(app.sidebar.radio[0].options) == PAGES


@pytest.mark.parametrize("page", PAGES)
def test_dashboard_page(app, page):

    app.sidebar.radio[0].set_value(page).run(timeout=120)

    exceptions = [str(item.value) for item in app.exception]

    errors = [str(item.value) for item in app.error]

    assert not exceptions, f"{page}: {exceptions}"

    assert not errors, f"{page}: {errors}"

    placeholders = [
        str(item.value)
        for item in app.info
        if "under development" in str(item.value).lower()
    ]

    assert not placeholders, f"{page}: Module not implemented"
