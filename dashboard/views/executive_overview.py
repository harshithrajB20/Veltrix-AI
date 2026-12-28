"""Executive business intelligence dashboard."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.kpi import kpi_card
from dashboard.services.data_loader import (
    format_currency,
    format_number,
    format_percentage,
    load_report,
)


def render():

    st.markdown(
        """
        <div class="hero-banner">
            <h1>Executive Overview</h1>
            <p>Enterprise-wide retail and operational intelligence</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    business = load_report("business_overview.csv").iloc[0]
    finance = load_report("financial_overview.csv").iloc[0]
    delivery = load_report("delivery_performance_overview.csv").iloc[0]
    retention = load_report("customer_retention_overview.csv").iloc[0]

    monthly = load_report("monthly_sales_performance.csv")
    regional = load_report("regional_market_performance.csv")
    categories = load_report("category_performance_overview.csv")

    # -------------------------
    # PRIMARY BUSINESS KPIs
    # -------------------------

    metrics = [
        (
            "Total Orders",
            format_number(business["total_orders"]),
            "Historical order records",
            "📦",
        ),
        (
            "Unique Customers",
            format_number(business["unique_customers"]),
            "Total unique customers",
            "👥",
        ),
        (
            "Merchandise Value",
            format_currency(finance["total_merchandise_value"]),
            "Historical merchandise value",
            "💰",
        ),
        (
            "Recorded Payments",
            format_currency(finance["total_recorded_payments"]),
            "Total recorded payment value",
            "💳",
        ),
        (
            "Total Products",
            format_number(business["total_products"]),
            "Product catalogue",
            "🛍️",
        ),
        (
            "Total Sellers",
            format_number(business["total_sellers"]),
            "Registered sellers",
            "🏪",
        ),
        (
            "On-Time Delivery",
            format_percentage(delivery["on_time_rate"]),
            "Evaluated deliveries",
            "🚚",
        ),
        (
            "Repeat Purchase Rate",
            format_percentage(retention["repeat_purchase_rate"]),
            "Retention analysis population",
            "🔄",
        ),
    ]

    for start in range(0, len(metrics), 4):
        columns = st.columns(4)

        for column, metric in zip(columns, metrics[start : start + 4]):
            with column:
                kpi_card(*metric)

    st.divider()

    # -------------------------
    # SALES TREND
    # -------------------------

    monthly = monthly.copy()

    monthly["sales_month"] = pd.to_datetime(monthly["sales_month"])

    monthly = monthly.sort_values("sales_month")

    fig_sales = px.area(
        monthly,
        x="sales_month",
        y="merchandise_value",
        title="Monthly Merchandise Sales",
        labels={
            "sales_month": "Month",
            "merchandise_value": "Sales (BRL)",
        },
        color_discrete_sequence=["#2563EB"],
    )

    fig_sales.update_layout(
        template="plotly_white",
        height=360,
        margin={"l": 15, "r": 15, "t": 55, "b": 15},
        yaxis_tickprefix="R$ ",
    )

    fig_sales.update_traces(
        line={"width": 3},
        hovertemplate="Month: %{x|%Y-%m}<br>Sales: R$ %{y:,.2f}<extra></extra>",
    )

    st.plotly_chart(fig_sales, width="stretch")

    # -------------------------
    # REGIONAL AND CATEGORY
    # -------------------------

    left, right = st.columns(2)

    with left:
        top_regions = regional.nlargest(10, "merchandise_value").sort_values(
            "merchandise_value"
        )

        fig_region = px.bar(
            top_regions,
            x="merchandise_value",
            y="customer_state",
            orientation="h",
            title="Top 10 Regional Markets",
            labels={
                "customer_state": "State",
                "merchandise_value": "Sales (BRL)",
            },
            color_discrete_sequence=["#2563EB"],
        )

        fig_region.update_layout(
            template="plotly_white",
            height=420,
            xaxis_tickprefix="R$ ",
        )

        st.plotly_chart(fig_region, width="stretch")

    with right:
        top_categories = categories.nlargest(10, "merchandise_value").sort_values(
            "merchandise_value"
        )

        fig_category = px.bar(
            top_categories,
            x="merchandise_value",
            y="category",
            orientation="h",
            title="Top 10 Product Categories",
            labels={
                "category": "Category",
                "merchandise_value": "Sales (BRL)",
            },
            color_discrete_sequence=["#0D9488"],
        )

        fig_category.update_layout(
            template="plotly_white",
            height=420,
            xaxis_tickprefix="R$ ",
        )

        st.plotly_chart(fig_category, width="stretch")

    # -------------------------
    # OPERATIONAL PERFORMANCE
    # -------------------------

    st.subheader("Operational Performance")

    left, right = st.columns(2)

    with left:
        delivery_data = pd.DataFrame(
            {
                "Status": ["On Time", "Late"],
                "Orders": [
                    delivery["on_time_orders"],
                    delivery["late_orders"],
                ],
            }
        )

        fig_delivery = px.pie(
            delivery_data,
            names="Status",
            values="Orders",
            hole=0.65,
            title="Delivery Performance",
            color="Status",
            color_discrete_map={
                "On Time": "#0D9488",
                "Late": "#EF4444",
            },
        )

        fig_delivery.update_layout(
            template="plotly_white",
            height=350,
        )

        st.plotly_chart(fig_delivery, width="stretch")

    with right:
        customer_data = pd.DataFrame(
            {
                "Customer Type": [
                    "One-Time Customers",
                    "Repeat Customers",
                ],
                "Customers": [
                    retention["one_time_customers"],
                    retention["repeat_customers"],
                ],
            }
        )

        fig_customer = px.pie(
            customer_data,
            names="Customer Type",
            values="Customers",
            hole=0.65,
            title="Customer Retention",
            color_discrete_sequence=[
                "#2563EB",
                "#0D9488",
            ],
        )

        fig_customer.update_layout(
            template="plotly_white",
            height=350,
        )

        st.plotly_chart(fig_customer, width="stretch")

    # -------------------------
    # BUSINESS INSIGHTS
    # -------------------------

    st.subheader("Strategic Business Insights")

    st.info(
        f"Customer retention opportunity: "
        f"the historical repeat purchase rate is "
        f"{retention['repeat_purchase_rate']:.2f}%. "
        "Evaluate targeted loyalty and retention campaigns."
    )

    st.success(
        f"Delivery performance: "
        f"{delivery['on_time_rate']:.2f}% of evaluated "
        "deliveries arrived on time."
    )

    st.warning(
        f"Financial reconciliation: recorded payments "
        f"and expected item value differ by "
        f"{format_currency(finance['net_difference'])}. "
        "Investigate the reconciliation categories "
        "before treating this as a financial loss."
    )

    st.caption(
        "Source: Veltrix AI historical analytics reports. "
        "Customer and delivery metrics use different "
        "eligible populations. Figures are not live."
    )

    with st.expander("View and download monthly sales data"):
        st.dataframe(
            monthly,
            width="stretch",
            hide_index=True,
        )

        st.download_button(
            "Download Sales Report",
            monthly.to_csv(index=False),
            file_name="veltrix_monthly_sales.csv",
            mime="text/csv",
        )
