from dashboard.views._batch_common import *


def render():
    hero("Geographic Intelligence", "Brazilian regional market performance")
    d0 = read("reports/analytics/geographic/regional_market_performance.csv")
    chart(
        d0,
        "customer_state",
        "merchandise_value",
        "Regional merchandise value",
        "bar",
        None,
        None,
    )
    table(d0, "Regional merchandise value")
    d1 = read("reports/analytics/geographic/regional_average_order_value.csv")
    chart(
        d1,
        "customer_state",
        "average_order_value",
        "Regional average order value",
        "bar",
        None,
        None,
    )
    table(d1, "Regional average order value")
    d2 = read("reports/analytics/geographic/regional_repeat_purchase.csv")
    chart(
        d2,
        "customer_state",
        "repeat_purchase_rate",
        "Regional repeat purchase rate (%)",
        "bar",
        None,
        None,
    )
    table(d2, "Regional repeat purchase rate (%)")
    d3 = read("reports/analytics/geographic/regional_monthly_sales.csv")
    chart(
        d3,
        "sales_month",
        "merchandise_value",
        "Regional monthly sales",
        "line",
        "customer_state",
        None,
    )
    table(d3, "Regional monthly sales")
    d4 = read("reports/analytics/geographic/top_50_cities.csv")
    chart(d4, "customer_city", "merchandise_value", "Top cities", "bar", None, 20)
    table(d4, "Top cities")
    d5 = read("reports/analytics/geographic/regional_market_opportunities.csv")
    chart(
        d5,
        "customer_state",
        "average_order_value",
        "Market opportunity segments",
        "bar",
        "market_segment",
        None,
    )
    table(d5, "Market opportunity segments")
    geo = read("reports/analytics/geographic/geographic_dashboard_data.csv").dropna(
        subset=["latitude", "longitude"]
    )
    geo = geo[
        geo.mapping_status.eq("Mapped")
        & geo.latitude.between(-90, 90)
        & geo.longitude.between(-180, 180)
    ]
    if not geo.empty:
        fig = px.scatter_geo(
            geo,
            lat="latitude",
            lon="longitude",
            size="total_orders",
            color="customer_state",
            scope="south america",
            title="Mapped postal-prefix order volume",
            size_max=18,
        )
        st.plotly_chart(fig, width="stretch")
