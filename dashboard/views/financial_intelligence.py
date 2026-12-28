from dashboard.views._batch_common import *


def render():
    hero("Financial Intelligence", "Payment behavior and reconciliation")
    cards(
        read("reports/analytics/financial_reconciliation/financial_overview.csv"),
        [
            ("total_merchandise_value", "Merchandise", "money"),
            ("total_freight_value", "Freight", "money"),
            ("total_recorded_payments", "Payments", "money"),
            ("net_difference", "Net difference", "money"),
        ],
    )
    d0 = read(
        "reports/analytics/financial_reconciliation/monthly_financial_reconciliation.csv"
    )
    chart(
        d0,
        "sales_month",
        "net_difference",
        "Monthly reconciliation difference",
        "line",
        None,
        None,
    )
    table(d0, "Monthly reconciliation difference")
    d1 = read("reports/analytics/financial_reconciliation/reconciliation_summary.csv")
    chart(
        d1,
        "reconciliation_status",
        "total_orders",
        "Reconciliation status",
        "bar",
        None,
        None,
    )
    table(d1, "Reconciliation status")
    d2 = read(
        "reports/analytics/financial_reconciliation/financial_review_priorities.csv"
    )
    chart(
        d2,
        "review_priority",
        "absolute_difference",
        "Financial review priorities",
        "bar",
        None,
        None,
    )
    table(d2, "Financial review priorities")
    d3 = read("reports/analytics/payment_behaviour/payment_method_distribution.csv")
    chart(
        d3,
        "payment_type",
        "total_transactions",
        "Payment method volume",
        "bar",
        None,
        None,
    )
    table(d3, "Payment method volume")
    d4 = read("reports/analytics/payment_behaviour/payment_value_contribution.csv")
    chart(
        d4,
        "payment_type",
        "payment_value",
        "Payment value contribution",
        "bar",
        None,
        None,
    )
    table(d4, "Payment value contribution")
    d5 = read("reports/analytics/payment_behaviour/installment_segmentation.csv")
    chart(
        d5,
        "installment_segment",
        "total_payment_value",
        "Installment segments",
        "bar",
        None,
        None,
    )
    table(d5, "Installment segments")
    d6 = read("reports/analytics/payment_behaviour/monthly_payment_trends.csv")
    chart(
        d6,
        "sales_month",
        "total_payment_value",
        "Payment trends",
        "line",
        "payment_type",
        None,
    )
    table(d6, "Payment trends")
    st.info("Reconciliation differences are not necessarily losses or fraud.")
