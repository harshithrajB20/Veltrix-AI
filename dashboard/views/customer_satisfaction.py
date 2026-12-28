from dashboard.views._batch_common import *


def render():
    hero(
        "Customer Satisfaction", "Historical review patterns and delivery associations"
    )
    cards(
        read("reports/analytics/customer_satisfaction/review_overview.csv"),
        [
            ("total_reviews", "Reviews", "num"),
            ("average_review_score", "Average score", "decimal"),
            ("positive_review_rate", "Positive rate", "pct"),
            ("negative_reviews", "Negative reviews", "num"),
        ],
    )
    d0 = read("reports/analytics/customer_satisfaction/review_score_distribution.csv")
    chart(
        d0,
        "review_score",
        "total_reviews",
        "Review score distribution",
        "bar",
        None,
        None,
    )
    table(d0, "Review score distribution")
    d1 = read(
        "reports/analytics/customer_satisfaction/monthly_customer_satisfaction.csv"
    )
    chart(
        d1,
        "review_month",
        "average_review_score",
        "Monthly review score",
        "line",
        None,
        None,
    )
    table(d1, "Monthly review score")
    d2 = read("reports/analytics/customer_satisfaction/delivery_vs_satisfaction.csv")
    chart(
        d2,
        "delivery_status",
        "negative_review_rate",
        "Negative review rate by delivery (%)",
        "bar",
        None,
        None,
    )
    table(d2, "Negative review rate by delivery (%)")
    d3 = read("reports/analytics/customer_satisfaction/delay_vs_satisfaction.csv")
    chart(
        d3,
        "delay_segment",
        "average_review_score",
        "Review score by delay",
        "bar",
        None,
        None,
    )
    table(d3, "Review score by delay")
    d4 = read("reports/analytics/customer_satisfaction/freight_vs_satisfaction.csv")
    chart(
        d4,
        "freight_segment",
        "negative_review_rate",
        "Negative review rate by freight (%)",
        "bar",
        None,
        None,
    )
    table(d4, "Negative review rate by freight (%)")
    d5 = read(
        "reports/analytics/customer_satisfaction/regional_customer_satisfaction.csv"
    )
    chart(
        d5,
        "customer_state",
        "negative_review_rate",
        "Regional negative review rate (%)",
        "bar",
        None,
        None,
    )
    table(d5, "Regional negative review rate (%)")
    st.info("Observed associations do not establish causality.")
