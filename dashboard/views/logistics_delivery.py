from dashboard.views._batch_common import *


def render():
    hero("Logistics & Delivery", "Delivery reliability and fulfillment")
    cards(
        read("reports/analytics/logistics/delivery_performance_overview.csv"),
        [
            ("evaluated_deliveries", "Evaluated deliveries", "num"),
            ("average_delivery_days", "Average days", "decimal"),
            ("late_orders", "Late orders", "num"),
            ("on_time_rate", "On-time rate", "pct"),
        ],
    )
    d0 = read("reports/analytics/logistics/monthly_delivery_performance.csv")
    chart(
        d0,
        "sales_month",
        "late_delivery_rate",
        "Monthly late delivery rate (%)",
        "line",
        None,
        None,
    )
    table(d0, "Monthly late delivery rate (%)")
    d1 = read("reports/analytics/logistics/regional_delivery_performance.csv")
    chart(
        d1,
        "customer_state",
        "late_delivery_rate",
        "Regional late rate (%)",
        "bar",
        None,
        None,
    )
    table(d1, "Regional late rate (%)")
    d2 = read("reports/analytics/logistics/delay_severity_distribution.csv")
    chart(d2, "delay_segment", "late_orders", "Delay severity", "bar", None, None)
    table(d2, "Delay severity")
    d3 = read("reports/analytics/logistics/delivery_speed_distribution.csv")
    chart(d3, "delivery_segment", "total_orders", "Delivery speed", "bar", None, None)
    table(d3, "Delivery speed")
    d4 = read("reports/analytics/logistics/route_delivery_comparison.csv")
    chart(
        d4,
        "route_type",
        "average_delivery_days",
        "Route delivery duration",
        "bar",
        None,
        None,
    )
    table(d4, "Route delivery duration")
    d5 = read("reports/analytics/logistics/regional_freight_analysis.csv")
    chart(
        d5,
        "customer_state",
        "freight_percentage",
        "Regional freight percentage",
        "bar",
        None,
        None,
    )
    table(d5, "Regional freight percentage")
    st.info(
        "Compare regional rates alongside evaluated order counts; small samples can be unstable."
    )
