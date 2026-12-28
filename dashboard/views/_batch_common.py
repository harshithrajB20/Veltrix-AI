from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.kpi import kpi_card

ROOT = Path(__file__).resolve().parents[2]


@st.cache_data(show_spinner=False, ttl=300)
def read(path):
    return pd.read_csv(ROOT / path, low_memory=False)


def hero(title, subtitle):
    st.markdown(
        f'<div class="hero-banner"><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )


def cards(df, fields):
    cols = st.columns(min(4, len(fields)))
    for i, (key, label, kind) in enumerate(fields):
        value = df.iloc[0][key]
        fmt = {
            "money": lambda x: f"R$ {x:,.2f}",
            "pct": lambda x: f"{x:.2f}%",
            "num": lambda x: f"{x:,.0f}",
            "decimal": lambda x: f"{x:,.2f}",
        }
        with cols[i % len(cols)]:
            kpi_card(label, fmt[kind](value), "Historical report")


def chart(df, x, y, title, kind="bar", color=None, limit=None):
    if limit:
        df = df.nlargest(limit, y)
    if kind == "line":
        df = df.sort_values(x)
    fig = getattr(px, kind)(
        df,
        x=x,
        y=y,
        title=title,
        color=color,
        template="plotly_white",
        color_discrete_sequence=["#2563EB", "#0D9488", "#F59E0B", "#8B5CF6"],
    )
    fig.update_layout(height=390, margin={"l": 15, "r": 15, "t": 55, "b": 20})
    st.plotly_chart(fig, width="stretch")


def table(df, name):
    df = df.drop(columns=["customer_unique_id", "order_id"], errors="ignore")
    with st.expander(name):
        st.dataframe(df, width="stretch", hide_index=True)
        st.download_button(
            "Download CSV",
            df.to_csv(index=False),
            file_name=name.lower().replace(" ", "_") + ".csv",
            mime="text/csv",
            key=name,
        )
