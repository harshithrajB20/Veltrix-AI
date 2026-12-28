"""Customer behavior and retention intelligence dashboard."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.components.kpi import kpi_card
from dashboard.services.data_loader import (
    format_number,
    format_percentage,
    load_report,
)

BLUE = "#2563EB"
TEAL = "#0D9488"
RED = "#EF4444"
ORANGE = "#F59E0B"
NAVY = "#172B4D"

PALETTE = [
    BLUE,
    TEAL,
    ORANGE,
    RED,
    "#8B5CF6",
    "#64748B",
]


def show_chart(fig, height=380):

    fig.update_layout(
        template="plotly_white",
        height=height,
        margin={"l": 20, "r": 20, "t": 60, "b": 20},
        legend={"orientation": "h"},
    )

    st.plotly_chart(fig, width="stretch")


def render():

    st.markdown(
        """
        <div class="hero-banner">
            <h1>Customer & Retention Intelligence</h1>
            <p>Customer behavior, loyalty, cohort retention
            and historical customer value</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # LOAD REPORTS

    overview = load_report("customer_retention_overview.csv").iloc[0]

    interval = load_report("purchase_interval_analysis.csv").iloc[0]

    cohort = load_report("customer_cohort_matrix.csv")

    cohort_detail = load_report("customer_cohort_retention.csv")

    inactivity = load_report("customer_inactivity_analysis.csv")

    spending = load_report("customer_spending_segmentation.csv")

    high_value = load_report("high_value_customers.csv")

    lifetime = load_report("historical_customer_lifetime_value.csv")

    monthly = load_report("monthly_new_vs_returning_customers.csv").copy()

    frequency = load_report("purchase_frequency_distribution.csv")

    validation = load_report("customer_retention_summary.csv")

    # KPI CARDS

    metrics = [
        (
            "Total Customers",
            format_number(overview["total_customers"]),
            "Retention analysis population",
            "👥",
        ),
        (
            "One-Time Customers",
            format_number(overview["one_time_customers"]),
            "Single observed purchase",
            "👤",
        ),
        (
            "Repeat Customers",
            format_number(overview["repeat_customers"]),
            "Multiple observed purchases",
            "🔄",
        ),
        (
            "Repeat Purchase Rate",
            format_percentage(overview["repeat_purchase_rate"]),
            "Historical retention indicator",
            "🎯",
        ),
        (
            "Orders per Customer",
            f"{overview['average_orders_per_customer']:.2f}",
            "Average purchase frequency",
            "📦",
        ),
        (
            "Maximum Customer Orders",
            format_number(overview["maximum_customer_orders"]),
            "Highest observed frequency",
            "🏆",
        ),
        (
            "Average Purchase Gap",
            f"{interval['average_days_between_purchases']:.2f} days",
            "Repeat purchase intervals",
            "📅",
        ),
        (
            "Intervals Within 30 Days",
            format_percentage(interval["intervals_within_30_days_percentage"]),
            "Share of repeat purchase intervals",
            "⏱️",
        ),
    ]

    for start in range(0, len(metrics), 4):
        columns = st.columns(4)

        for column, metric in zip(columns, metrics[start : start + 4]):
            with column:
                kpi_card(*metric)

    st.divider()

    # CUSTOMER RETENTION OVERVIEW

    st.subheader("Customer Retention Overview")

    left, right = st.columns(2)

    with left:
        retention = pd.DataFrame(
            {
                "Customer Type": [
                    "One-Time Customers",
                    "Repeat Customers",
                ],
                "Customers": [
                    overview["one_time_customers"],
                    overview["repeat_customers"],
                ],
            }
        )

        fig = px.pie(
            retention,
            names="Customer Type",
            values="Customers",
            hole=0.65,
            title="Customer Retention Distribution",
            color_discrete_sequence=[BLUE, TEAL],
        )

        fig.update_traces(textinfo="percent+label")

        show_chart(fig)

    with right:
        fig = px.bar(
            frequency,
            x="purchase_frequency",
            y="customer_count",
            title="Customer Purchase Frequency",
            labels={
                "purchase_frequency": "Number of Orders",
                "customer_count": "Customers",
            },
            color_discrete_sequence=[BLUE],
            hover_data=["customer_percentage"],
        )

        show_chart(fig)

    # MONTHLY CUSTOMER ACQUISITION

    st.divider()
    st.subheader("Customer Acquisition & Returning Customers")

    monthly["purchase_month"] = pd.to_datetime(monthly["purchase_month"])

    monthly = monthly.sort_values("purchase_month")

    start, end = st.select_slider(
        "Select analysis period",
        options=monthly["purchase_month"].tolist(),
        value=(
            monthly["purchase_month"].min(),
            monthly["purchase_month"].max(),
        ),
        format_func=lambda x: x.strftime("%b %Y"),
    )

    filtered = monthly[monthly["purchase_month"].between(start, end)].copy()

    st.caption(
        "The selected period applies to monthly customer "
        "charts and their download only. Other sections "
        "use the full historical reports."
    )

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=filtered["purchase_month"],
            y=filtered["new_customers"],
            name="New Customers",
            marker_color=BLUE,
        )
    )

    fig.add_trace(
        go.Bar(
            x=filtered["purchase_month"],
            y=filtered["returning_customers"],
            name="Returning Customers",
            marker_color=TEAL,
        )
    )

    fig.update_layout(
        title="Monthly New vs Returning Customers",
        barmode="stack",
        xaxis_title="Month",
        yaxis_title="Customers",
    )

    show_chart(fig, height=420)

    fig = px.line(
        filtered,
        x="purchase_month",
        y="returning_customer_rate",
        markers=True,
        title="Monthly Returning Customer Rate",
        color_discrete_sequence=[TEAL],
        labels={
            "purchase_month": "Month",
            "returning_customer_rate": "Returning Rate (%)",
        },
    )

    fig.update_yaxes(ticksuffix="%")

    show_chart(fig)

    # COHORT RETENTION

    st.divider()
    st.subheader("Customer Cohort Retention")

    st.caption(
        "Each cohort represents customers grouped by "
        "their initial purchase month. Month 0 is the "
        "initial purchase period. Blank cells indicate "
        "unavailable observations."
    )

    cohort = cohort.copy()

    cohort["cohort_month"] = pd.to_datetime(cohort["cohort_month"]).dt.strftime("%Y-%m")

    month_columns = sorted(
        [col for col in cohort.columns if col.startswith("Month_")],
        key=lambda col: int(col.split("_")[1]),
    )

    include_initial = st.checkbox(
        "Include initial purchase month (Month 0)",
        value=False,
    )

    if not include_initial:
        month_columns = [col for col in month_columns if col != "Month_0"]

    matrix = cohort.set_index("cohort_month")[month_columns]

    matrix = matrix.apply(pd.to_numeric, errors="coerce")

    fig = px.imshow(
        matrix,
        text_auto=".2f",
        aspect="auto",
        color_continuous_scale="Blues",
        title="Monthly Customer Cohort Retention (%)",
        labels={
            "x": "Months Since First Purchase",
            "y": "Customer Cohort",
            "color": "Retention (%)",
        },
    )

    fig.update_traces(
        hovertemplate=(
            "Cohort: %{y}<br>Period: %{x}<br>Retention: %{z:.2f}%<extra></extra>"
        )
    )

    show_chart(
        fig,
        height=max(500, len(matrix) * 28 + 120),
    )

    with st.expander("View detailed cohort retention data"):
        st.dataframe(
            cohort_detail,
            width="stretch",
            hide_index=True,
        )

    # CUSTOMER INACTIVITY

    st.divider()
    st.subheader("Customer Activity & Inactivity")

    left, right = st.columns(2)

    with left:
        fig = px.bar(
            inactivity,
            x="activity_status",
            y="customer_count",
            color="activity_status",
            title="Customer Activity Distribution",
            color_discrete_sequence=PALETTE,
            labels={
                "activity_status": "Activity Status",
                "customer_count": "Customers",
            },
            hover_data=["customer_percentage"],
        )

        show_chart(fig)

    with right:
        fig = px.bar(
            inactivity,
            x="activity_status",
            y="average_recency_days",
            color="activity_status",
            title="Average Recency by Activity Status",
            color_discrete_sequence=PALETTE,
            labels={
                "activity_status": "Activity Status",
                "average_recency_days": "Recency (Days)",
            },
        )

        show_chart(fig)

    st.caption(
        "Activity classifications are relative to the "
        "historical analysis reference date. They do not "
        "represent current customer activity."
    )

    st.dataframe(
        inactivity,
        width="stretch",
        hide_index=True,
    )

    # CUSTOMER SPENDING SEGMENTATION

    st.divider()
    st.subheader("Customer Spending Intelligence")

    left, right = st.columns(2)

    with left:
        fig = px.pie(
            spending,
            names="customer_segment",
            values="total_customers",
            hole=0.6,
            title="Customer Spending Segments",
            color_discrete_sequence=PALETTE,
        )

        show_chart(fig)

    with right:
        fig = px.bar(
            spending.sort_values(
                "total_merchandise_value",
                ascending=False,
            ),
            x="customer_segment",
            y="total_merchandise_value",
            color="customer_segment",
            title="Merchandise Value by Segment",
            color_discrete_sequence=PALETTE,
            labels={
                "customer_segment": "Segment",
                "total_merchandise_value": "Value (BRL)",
            },
        )

        fig.update_yaxes(tickprefix="R$ ")

        show_chart(fig)

    st.dataframe(
        spending,
        width="stretch",
        hide_index=True,
    )

    # HISTORICAL CUSTOMER LIFETIME VALUE

    st.divider()
    st.subheader("Historical Customer Lifetime Value")

    st.caption(
        "Observed historical spending, not a forecast "
        "of future customer lifetime value."
    )

    left, right = st.columns(2)

    with left:
        fig = px.bar(
            lifetime,
            x="customer_type",
            y="average_historical_customer_value",
            color="customer_type",
            title="Average Historical Customer Value",
            color_discrete_sequence=[BLUE, TEAL],
            labels={
                "customer_type": "Customer Type",
                "average_historical_customer_value": "Historical Value (BRL)",
            },
        )

        fig.update_yaxes(tickprefix="R$ ")

        show_chart(fig)

    with right:
        fig = px.bar(
            lifetime,
            x="customer_type",
            y="average_purchase_frequency",
            color="customer_type",
            title="Average Purchase Frequency",
            color_discrete_sequence=[BLUE, TEAL],
            labels={
                "customer_type": "Customer Type",
                "average_purchase_frequency": "Average Orders",
            },
        )

        show_chart(fig)

    st.dataframe(
        lifetime,
        width="stretch",
        hide_index=True,
    )

    # HIGH VALUE CUSTOMERS

    st.divider()
    st.subheader("High-Value Customer Intelligence")

    top_n = st.selectbox(
        "Number of customers",
        options=[10, 20, 50, 100],
        index=0,
    )

    top_customers = high_value.nlargest(top_n, "lifetime_spending").copy()

    # Avoid exposing individual customer identifiers.

    top_customers = top_customers.drop(
        columns=[
            "customer_unique_id",
            "first_purchase",
            "last_purchase",
        ],
        errors="ignore",
    )

    top_customers["customer_label"] = "Rank " + top_customers["customer_rank"].astype(
        str
    )

    fig = px.bar(
        top_customers.head(20).sort_values("lifetime_spending"),
        x="lifetime_spending",
        y="customer_label",
        orientation="h",
        title="Highest Historical Customer Spending",
        color_discrete_sequence=[TEAL],
        labels={
            "lifetime_spending": "Spending (BRL)",
            "customer_label": "Customer Rank",
        },
    )

    fig.update_xaxes(tickprefix="R$ ")

    show_chart(fig, height=550)

    st.dataframe(
        top_customers.drop(columns=["customer_label"]),
        width="stretch",
        hide_index=True,
    )

    # PURCHASE INTERVAL ANALYSIS

    st.divider()
    st.subheader("Repeat Purchase Interval Analysis")

    columns = st.columns(4)

    interval_metrics = [
        (
            "Observed Intervals",
            format_number(interval["repeat_purchase_intervals"]),
        ),
        (
            "Average Gap",
            f"{interval['average_days_between_purchases']:.2f} days",
        ),
        (
            "Minimum Gap",
            f"{interval['minimum_purchase_gap']:.2f} days",
        ),
        (
            "Maximum Gap",
            f"{interval['maximum_purchase_gap']:.2f} days",
        ),
    ]

    for column, metric in zip(columns, interval_metrics):
        with column:
            st.metric(*metric)

    # STRATEGIC INSIGHTS

    st.divider()
    st.subheader("Strategic Customer Insights")

    one_time = lifetime.loc[
        lifetime["customer_type"] == "One-time Customer",
        "average_historical_customer_value",
    ]

    repeat = lifetime.loc[
        lifetime["customer_type"] == "Repeat Customer",
        "average_historical_customer_value",
    ]

    if not one_time.empty and not repeat.empty and one_time.iloc[0] > 0:
        uplift = (repeat.iloc[0] / one_time.iloc[0] - 1) * 100

        st.success(
            f"Repeat customers generated "
            f"{uplift:.2f}% more historical merchandise "
            "value per customer than one-time customers. "
            "Evaluate loyalty and repeat-purchase campaigns."
        )

    st.info(
        f"The observed repeat purchase rate is "
        f"{overview['repeat_purchase_rate']:.2f}%. "
        "Test post-purchase engagement, personalized "
        "recommendations and retention incentives."
    )

    st.info(
        f"{interval['intervals_within_30_days_percentage']:.2f}% "
        "of observed repeat purchase intervals occurred "
        "within 30 days. Test follow-up campaigns "
        "during this period."
    )

    st.warning(
        "Historical inactivity does not establish churn. "
        "Retention strategies should be evaluated through "
        "controlled experiments before implementation."
    )

    # REPORT EXPORTS

    st.divider()
    st.subheader("Export Customer Intelligence")

    left, middle, right = st.columns(3)

    with left:
        st.download_button(
            "Download Monthly Customers",
            filtered.to_csv(index=False),
            file_name="veltrix_monthly_customers.csv",
            mime="text/csv",
        )

    with middle:
        st.download_button(
            "Download Cohort Report",
            cohort_detail.to_csv(index=False),
            file_name="veltrix_cohort_retention.csv",
            mime="text/csv",
        )

    with right:
        st.download_button(
            "Download Spending Segments",
            spending.to_csv(index=False),
            file_name="veltrix_customer_spending.csv",
            mime="text/csv",
        )

    with st.expander("Analytics execution summary"):
        st.dataframe(
            validation,
            width="stretch",
            hide_index=True,
        )

    st.caption(
        "Source: Veltrix AI historical customer analytics. "
        "Customer populations and observation windows may "
        "differ from other business reports. "
        "All monetary values are in BRL."
    )
