"""Sales and revenue intelligence dashboard."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.components.kpi import kpi_card
from dashboard.services.data_loader import (
    format_currency,
    format_number,
    load_report,
)

BLUE = "#2563EB"
TEAL = "#0D9488"
RED = "#EF4444"


def prepare_monthly_report(df):
    """Prepare monthly reports without deprecated inplace operations."""

    df = df.copy()

    df["sales_month"] = pd.to_datetime(
        df["sales_month"],
        format="mixed",
    )

    return df.sort_values("sales_month").reset_index(drop=True)


def show_chart(fig, currency=False):
    """Apply consistent dashboard chart styling."""

    fig.update_layout(
        template="plotly_white",
        height=380,
        margin={"l": 20, "r": 20, "t": 60, "b": 20},
        hovermode="x unified",
        legend={"orientation": "h"},
    )

    if currency:
        fig.update_yaxes(tickprefix="R$ ")

    st.plotly_chart(fig, width="stretch")


def render():
    """Render the sales and revenue intelligence dashboard."""

    st.markdown(
        """
        <div class="hero-banner">
            <h1>Sales & Revenue Intelligence</h1>
            <p>Historical sales performance, growth,
            seasonality and revenue opportunities</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ==================================================
    # LOAD AND PREPARE REPORTS
    # ==================================================

    sales = prepare_monthly_report(load_report("monthly_sales_performance.csv"))

    aov = prepare_monthly_report(load_report("monthly_average_order_value.csv"))

    mom = prepare_monthly_report(load_report("month_over_month_growth.csv"))

    yoy = prepare_monthly_report(load_report("year_over_year_growth.csv"))

    rolling = prepare_monthly_report(load_report("rolling_three_month_average.csv"))

    cumulative = prepare_monthly_report(load_report("cumulative_sales.csv"))

    ranking = prepare_monthly_report(load_report("monthly_sales_ranking.csv"))

    seasonal = load_report("seasonal_purchasing_patterns.csv").copy()

    if sales.empty:
        st.warning("No sales records are available.")
        return

    # ==================================================
    # INTERACTIVE FILTERS
    # ==================================================

    st.subheader("Analysis Filters")

    minimum_date = sales["sales_month"].min().date()
    maximum_date = sales["sales_month"].max().date()

    left, right = st.columns(2)

    with left:
        start_date = st.date_input(
            "Start date",
            value=minimum_date,
            min_value=minimum_date,
            max_value=maximum_date,
        )

    with right:
        end_date = st.date_input(
            "End date",
            value=maximum_date,
            min_value=minimum_date,
            max_value=maximum_date,
        )

    if start_date > end_date:
        st.error("Start date must be before or equal to end date.")
        return

    start = pd.Timestamp(start_date).to_period("M").to_timestamp()

    end = pd.Timestamp(end_date).to_period("M").to_timestamp()

    def filter_period(df):

        return df[df["sales_month"].between(start, end)].copy()

    filtered = filter_period(sales)

    if filtered.empty:
        st.warning("No sales records in the selected period.")

        return

    aov_filtered = filter_period(aov)
    mom_filtered = filter_period(mom)
    yoy_filtered = filter_period(yoy)
    rolling_filtered = filter_period(rolling)
    cumulative_filtered = filter_period(cumulative)
    ranking_filtered = filter_period(ranking)

    st.caption(
        "Date filters operate at monthly granularity. "
        "Missing months are not assumed to have zero sales."
    )

    # ==================================================
    # KPI CALCULATIONS
    # ==================================================

    total_sales = filtered["merchandise_value"].sum()

    total_orders = filtered["total_orders"].sum()

    total_payments = filtered["recorded_payments"].sum()

    total_freight = filtered["freight_value"].sum()

    total_items = filtered["items_sold"].sum()

    average_order_value = total_sales / total_orders if total_orders > 0 else 0

    best_month = filtered.loc[filtered["merchandise_value"].idxmax()]

    metrics = [
        (
            "Merchandise Sales",
            format_currency(total_sales),
            "Selected period",
            "💰",
        ),
        (
            "Total Orders",
            format_number(total_orders),
            "Selected period",
            "📦",
        ),
        (
            "Recorded Payments",
            format_currency(total_payments),
            "Selected period",
            "💳",
        ),
        (
            "Average Order Value",
            format_currency(average_order_value),
            "Merchandise value per order",
            "📊",
        ),
        (
            "Items Sold",
            format_number(total_items),
            "Selected period",
            "🛍️",
        ),
        (
            "Freight Value",
            format_currency(total_freight),
            "Total freight charges",
            "🚚",
        ),
        (
            "Best Sales Month",
            best_month["sales_month"].strftime("%b %Y"),
            format_currency(best_month["merchandise_value"]),
            "🏆",
        ),
        (
            "Observed Months",
            format_number(filtered["sales_month"].nunique()),
            "Months with available records",
            "📅",
        ),
    ]

    for start_index in range(0, len(metrics), 4):
        columns = st.columns(4)

        for column, metric in zip(
            columns,
            metrics[start_index : start_index + 4],
        ):
            with column:
                kpi_card(*metric)

    st.divider()

    # ==================================================
    # MONTHLY SALES PERFORMANCE
    # ==================================================

    st.subheader("Sales Performance")

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=filtered["sales_month"],
            y=filtered["merchandise_value"],
            name="Merchandise Sales",
            mode="lines+markers",
            line={"color": BLUE, "width": 3},
            fill="tozeroy",
        )
    )

    fig.add_trace(
        go.Scatter(
            x=filtered["sales_month"],
            y=filtered["recorded_payments"],
            name="Recorded Payments",
            mode="lines",
            line={
                "color": TEAL,
                "width": 2,
                "dash": "dash",
            },
        )
    )

    fig.update_layout(
        title="Monthly Sales vs Recorded Payments",
        xaxis_title="Month",
        yaxis_title="Value (BRL)",
    )

    show_chart(fig, currency=True)

    left, right = st.columns(2)

    with left:
        fig = px.bar(
            filtered,
            x="sales_month",
            y="total_orders",
            title="Monthly Order Volume",
            labels={
                "sales_month": "Month",
                "total_orders": "Orders",
            },
            color_discrete_sequence=[BLUE],
        )

        show_chart(fig)

    with right:
        fig = px.line(
            aov_filtered,
            x="sales_month",
            y="average_order_value",
            title="Average Order Value Trend",
            markers=True,
            labels={
                "sales_month": "Month",
                "average_order_value": "Average Order Value",
            },
            color_discrete_sequence=[TEAL],
        )

        show_chart(fig, currency=True)

    # ==================================================
    # GROWTH INTELLIGENCE
    # ==================================================

    st.divider()

    st.subheader("Growth Intelligence")

    st.caption(
        "Growth rates may be unusually large when "
        "the comparison period has very low sales."
    )

    left, right = st.columns(2)

    with left:
        mom_valid = mom_filtered.dropna(subset=["mom_growth_percentage"]).copy()

        if mom_valid.empty:
            st.info("No comparable monthly growth data.")

        else:
            mom_valid["direction"] = mom_valid["mom_growth_percentage"].apply(
                lambda x: "Growth" if x >= 0 else "Decline"
            )

            fig = px.bar(
                mom_valid,
                x="sales_month",
                y="mom_growth_percentage",
                color="direction",
                title="Month-over-Month Growth",
                color_discrete_map={
                    "Growth": TEAL,
                    "Decline": RED,
                },
                labels={
                    "sales_month": "Month",
                    "mom_growth_percentage": "Growth (%)",
                },
            )

            fig.update_yaxes(ticksuffix="%")

            show_chart(fig)

    with right:
        yoy_valid = yoy_filtered.dropna(subset=["yoy_growth_percentage"])

        if yoy_valid.empty:
            st.info("No comparable yearly growth data.")

        else:
            fig = px.bar(
                yoy_valid,
                x="sales_month",
                y="yoy_growth_percentage",
                title="Year-over-Year Growth",
                color_discrete_sequence=[BLUE],
                labels={
                    "sales_month": "Month",
                    "yoy_growth_percentage": "Growth (%)",
                },
            )

            fig.update_yaxes(ticksuffix="%")

            show_chart(fig)

    # ==================================================
    # ROLLING SALES AVERAGE
    # ==================================================

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=rolling_filtered["sales_month"],
            y=rolling_filtered["monthly_sales"],
            name="Monthly Sales",
            line={
                "color": BLUE,
                "width": 2,
            },
        )
    )

    fig.add_trace(
        go.Scatter(
            x=rolling_filtered["sales_month"],
            y=rolling_filtered["rolling_three_month_average"],
            name="3-Month Rolling Average",
            line={
                "color": TEAL,
                "width": 4,
            },
        )
    )

    fig.update_layout(
        title="Sales Trend and Rolling Average",
        xaxis_title="Month",
        yaxis_title="Sales (BRL)",
    )

    show_chart(fig, currency=True)

    st.caption(
        "Rolling averages use the historical report's "
        "comparison windows, which may include months "
        "before the selected period."
    )

    # ==================================================
    # CUMULATIVE SALES
    # ==================================================

    fig = px.area(
        cumulative_filtered,
        x="sales_month",
        y="cumulative_sales",
        title="Historical Cumulative Sales",
        labels={
            "sales_month": "Month",
            "cumulative_sales": "Cumulative Sales",
        },
        color_discrete_sequence=[BLUE],
    )

    show_chart(fig, currency=True)

    st.caption(
        "Cumulative sales include earlier historical "
        "months before the selected start date."
    )

    # ==================================================
    # SEASONAL PURCHASING PATTERNS
    # ==================================================

    st.divider()

    st.subheader("Seasonal Purchasing Patterns")

    st.caption(
        "Seasonality uses the full historical dataset "
        "and is independent of the date filter."
    )

    seasonal = seasonal.sort_values("month_number")

    left, right = st.columns(2)

    with left:
        fig = px.bar(
            seasonal,
            x="month_name",
            y="average_monthly_sales",
            title="Average Sales by Calendar Month",
            color_discrete_sequence=[BLUE],
            labels={
                "month_name": "Month",
                "average_monthly_sales": "Average Sales",
            },
            hover_data=["observed_months"],
        )

        show_chart(fig, currency=True)

    with right:
        fig = px.bar(
            seasonal,
            x="month_name",
            y="average_monthly_orders",
            title="Average Orders by Calendar Month",
            color_discrete_sequence=[TEAL],
            labels={
                "month_name": "Month",
                "average_monthly_orders": "Average Orders",
            },
            hover_data=["observed_months"],
        )

        show_chart(fig)

    # ==================================================
    # MONTHLY PERFORMANCE RANKINGS
    # ==================================================

    st.divider()

    st.subheader("Monthly Performance Rankings")

    top_months = ranking_filtered.nlargest(
        10,
        "merchandise_value",
    ).copy()

    top_months["month_label"] = top_months["sales_month"].dt.strftime("%b %Y")

    top_months = top_months.sort_values("merchandise_value")

    fig = px.bar(
        top_months,
        x="merchandise_value",
        y="month_label",
        orientation="h",
        title="Top 10 Sales Months in Selected Period",
        color_discrete_sequence=[BLUE],
        labels={
            "month_label": "Month",
            "merchandise_value": "Sales (BRL)",
        },
    )

    fig.update_xaxes(tickprefix="R$ ")

    show_chart(fig)

    ranking_table = ranking_filtered.sort_values(
        "merchandise_value",
        ascending=False,
    ).copy()

    ranking_table["period_sales_rank"] = (
        ranking_table["merchandise_value"]
        .rank(
            method="min",
            ascending=False,
        )
        .astype(int)
    )

    ranking_table = ranking_table.rename(
        columns={
            "sales_rank": "historical_sales_rank",
            "order_volume_rank": "historical_order_rank",
        }
    )

    ranking_table["sales_month"] = ranking_table["sales_month"].dt.strftime("%Y-%m")

    st.dataframe(
        ranking_table,
        width="stretch",
        hide_index=True,
    )

    # ==================================================
    # STRATEGIC BUSINESS INSIGHTS
    # ==================================================

    st.divider()

    st.subheader("Strategic Business Insights")

    st.success(
        f"Highest sales month: "
        f"{best_month['sales_month'].strftime('%B %Y')} "
        f"generated "
        f"{format_currency(best_month['merchandise_value'])} "
        "in merchandise sales."
    )

    st.info(
        f"The selected period generated "
        f"{format_currency(average_order_value)} "
        "in merchandise value per order. "
        "Evaluate cross-selling and product bundles "
        "as potential opportunities."
    )

    st.warning(
        "Historical growth rates can be affected by "
        "partial months, missing periods and low "
        "comparison-period sales. Validate these "
        "conditions before making business decisions."
    )

    # ==================================================
    # REPORT EXPORTS
    # ==================================================

    st.divider()

    st.subheader("Export Sales Intelligence")

    left, right = st.columns(2)

    with left:
        st.download_button(
            label="Download Filtered Sales Report",
            data=filtered.to_csv(index=False),
            file_name="veltrix_filtered_sales.csv",
            mime="text/csv",
        )

    with right:
        st.download_button(
            label="Download Performance Rankings",
            data=ranking_table.to_csv(index=False),
            file_name="veltrix_sales_rankings.csv",
            mime="text/csv",
        )

    with st.expander("View underlying sales data"):
        st.dataframe(
            filtered,
            width="stretch",
            hide_index=True,
        )

    st.caption(
        "Source: Veltrix AI historical e-commerce reports. "
        "All monetary values are in Brazilian reais (BRL). "
        "Merchandise sales and recorded payments "
        "are distinct financial measures."
    )
