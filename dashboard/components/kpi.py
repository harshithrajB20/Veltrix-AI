"""Reusable KPI components for Veltrix AI."""

from html import escape

import streamlit as st


def kpi_card(label, value, description="", icon=""):
    """Render a reusable business KPI card."""

    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-icon">{escape(str(icon))}</div>
            <div class="kpi-label">{escape(str(label))}</div>
            <div class="kpi-value">{escape(str(value))}</div>
            <div class="kpi-description">
                {escape(str(description))}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
