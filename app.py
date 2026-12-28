"""Veltrix AI - Retail & Operational Intelligence Platform."""

import importlib
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Veltrix AI | Intelligence Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# APPLICATION MODULE REGISTRY

MODULES = {
    "Executive Overview": "executive_overview",
    "Sales & Revenue": "sales_revenue",
    "Customer & Retention": "customer_retention",
    "Customer Segmentation": "customer_segmentation",
    "Product & Seller": "product_seller",
    "Logistics & Delivery": "logistics_delivery",
    "Geographic Intelligence": "geographic_intelligence",
    "Financial Intelligence": "financial_intelligence",
    "Customer Satisfaction": "customer_satisfaction",
    "Sales Forecasting": "sales_forecasting",
    "AI Delivery Risk": "delivery_risk",
    "AI Review Risk": "review_risk",
    "Business Recommendations": "business_recommendations",
    "Model Performance": "model_performance",
    "About Veltrix AI": "about",
}


def load_css():
    """Load application styling."""

    css_file = ROOT / "assets" / "css" / "style.css"

    if css_file.exists():
        st.markdown(
            f"<style>{css_file.read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True,
        )


def module_exists(module_name):
    """Check whether a dashboard module exists."""

    return (ROOT / "dashboard" / "views" / f"{module_name}.py").is_file()


def render_page(page):
    """Dynamically load and render the selected page."""

    module_name = MODULES[page]

    if not module_exists(module_name):
        st.title(page)

        st.info("This intelligence module is currently under development.")

        return

    try:
        module = importlib.import_module(f"dashboard.views.{module_name}")

        if not callable(getattr(module, "render", None)):
            st.error(
                f"The module '{module_name}' does not contain a render() function."
            )
            return

        module.render()

    except Exception as error:  # noqa: BLE001
        st.error(f"Unable to load {page}: {error}")

        with st.expander("Technical error details"):
            st.exception(error)


def main():

    load_css()

    available_modules = sum(module_exists(module) for module in MODULES.values())

    with st.sidebar:
        st.title("VELTRIX AI")
        st.caption("Analyze. Predict. Optimize.")

        st.divider()

        st.markdown("### Intelligence Platform")

        page = st.radio(
            "Navigation",
            options=list(MODULES.keys()),
            label_visibility="collapsed",
        )

        st.divider()

        st.markdown("**Module Availability**")

        st.progress(available_modules / len(MODULES))

        st.caption(f"{available_modules} of {len(MODULES)} module files available")

        st.divider()

        st.markdown("**Data Environment**")
        st.caption("Historical E-Commerce Dataset")
        st.caption("Python | SQL | Machine Learning")
        st.caption("Business Intelligence & Analytics")

        if st.button(
            "Refresh Analytics Data",
            width="stretch",
        ):
            st.cache_data.clear()
            st.rerun()

        st.divider()

        st.caption("VELTRIX AI | Version 1.0")
        st.caption("Retail & Operational Intelligence")

    render_page(page)


if __name__ == "__main__":
    main()
