
"""
VELTRIX AI - Advanced Analytics Batch 2

Geographic intelligence, payment behaviour
and financial reconciliation.
"""

from decimal import Decimal
from time import perf_counter

import pandas as pd

from database import get_engine

from advanced_analytics import (
    execute_module,
    decimal_sum,
    read_report,
    REPORT_DIR
)


MODULES = {
    "geographic": {
        "sql_file": "08_geographic.sql",
        "queries": [
            "regional_market_performance",
            "top_50_cities",
            "regional_sales_contribution",
            "regional_average_order_value",
            "regional_repeat_purchase",
            "regional_monthly_sales",
            "regional_top_categories",
            "interstate_trade",
            "regional_market_opportunities",
            "geographic_dashboard_data",
        ]
    },

    "payment_behaviour": {
        "sql_file": "09_payment_behaviour.sql",
        "queries": [
            "payment_overview",
            "payment_method_distribution",
            "payment_value_contribution",
            "credit_card_installments",
            "installment_segmentation",
            "multiple_payment_methods",
            "monthly_payment_trends",
            "regional_payment_preferences",
            "payment_method_order_status",
            "payment_value_segmentation",
        ]
    },

    "financial_reconciliation": {
        "sql_file": "10_financial_reconciliation.sql",
        "queries": [
            "financial_overview",
            "order_level_reconciliation",
            "reconciliation_summary",
            "reconciliation_by_order_status",
            "monthly_financial_reconciliation",
            "missing_financial_records",
            "top_100_discrepancies",
            "payment_quality_exceptions",
            "non_delivered_order_payments",
            "financial_review_priorities",
        ]
    }
}


def validate_batch(results):

    geo = results["geographic"]
    payment = results["payment_behaviour"]
    finance = results["financial_reconciliation"]

    previous_sales = read_report(
        "monthly_sales/monthly_sales_performance.csv"
    )

    executive_business = read_report(
        "business_overview.csv"
    ).iloc[0]

    executive_finance = read_report(
        "financial_performance.csv"
    ).iloc[0]

    executive_payments = read_report(
        "payment_performance.csv"
    ).iloc[0]

    expected_sales = decimal_sum(
        previous_sales["merchandise_value"]
    )

    expected_freight = decimal_sum(
        previous_sales["freight_value"]
    )

    expected_items = int(
        previous_sales["items_sold"].astype(int).sum()
    )

    expected_orders = int(
        previous_sales["total_orders"].astype(int).sum()
    )

    regional = geo["regional_market_performance"]
    trade = geo["interstate_trade"]
    map_data = geo["geographic_dashboard_data"]
    regional_share = geo["regional_sales_contribution"]

    p = payment["payment_overview"].iloc[0]

    payment_methods = payment[
        "payment_method_distribution"
    ]

    payment_total = Decimal(
        str(p["total_payment_value"])
    )

    transaction_count = int(
        p["total_payment_transactions"]
    )

    paid_orders = int(p["paid_orders"])

    f = finance["financial_overview"].iloc[0]

    reconciliation = finance[
        "order_level_reconciliation"
    ]

    summary = finance["reconciliation_summary"]

    expected_difference = Decimal(
        str(f["net_difference"])
    )

    total_orders = int(
        executive_business["total_orders"]
    )

    checks = {

        "regional_sales_reconciliation":
            decimal_sum(
                regional["merchandise_value"]
            ) == expected_sales,

        "regional_freight_reconciliation":
            decimal_sum(
                regional["freight_value"]
            ) == expected_freight,

        "regional_item_reconciliation":
            int(regional["items_sold"].sum())
            == expected_items,

        "regional_order_reconciliation":
            int(regional["total_orders"].sum())
            == expected_orders,

        "regional_sales_share":
            abs(decimal_sum(
                regional_share["sales_share"]
            ) - Decimal("100")) <= (
                Decimal("0.005") * len(regional_share)
            ),

        "interstate_sales_reconciliation":
            decimal_sum(
                trade["merchandise_value"]
            ) == expected_sales,

        "interstate_item_reconciliation":
            int(trade["items_sold"].sum())
            == expected_items,

        "geographic_map_sales":
            decimal_sum(
                map_data["merchandise_value"]
            ) == expected_sales,

        "geographic_map_orders":
            int(map_data["total_orders"].sum())
            == expected_orders,

        "geographic_coordinate_bounds":
            map_data["latitude"].dropna()
            .between(-34, 6).all()
            and map_data["longitude"].dropna()
            .between(-74, -28).all(),

        "payment_transaction_count":
            transaction_count == int(
                executive_payments[
                    "total_payment_transactions"
                ]
            ),

        "payment_value_reconciliation":
            payment_total == Decimal(
                executive_payments[
                    "total_recorded_payments"
                ]
            ),

        "payment_order_count":
            paid_orders == int(
                executive_payments[
                    "orders_with_payments"
                ]
            ),

        "payment_method_transactions":
            int(
                payment_methods[
                    "total_transactions"
                ].sum()
            ) == transaction_count,

        "payment_method_value":
            decimal_sum(
                payment_methods["total_payment_value"]
            ) == payment_total,

        "monthly_payment_value":
            decimal_sum(
                payment["monthly_payment_trends"][
                    "total_payment_value"
                ]
            ) == payment_total,

        "regional_payment_value":
            decimal_sum(
                payment["regional_payment_preferences"][
                    "total_payment_value"
                ]
            ) == payment_total,

        "multiple_payment_order_count":
            int(
                payment["multiple_payment_methods"][
                    "total_orders"
                ].sum()
            ) == paid_orders,

        "payment_segment_order_count":
            int(
                payment["payment_value_segmentation"][
                    "total_orders"
                ].sum()
            ) == paid_orders,

        "financial_merchandise_total":
            Decimal(str(
                f["total_merchandise_value"]
            )) == Decimal(
                executive_finance[
                    "total_merchandise_value"
                ]
            ),

        "financial_freight_total":
            Decimal(str(
                f["total_freight_value"]
            )) == Decimal(
                executive_finance[
                    "total_freight_value"
                ]
            ),

        "financial_payment_total":
            Decimal(str(
                f["total_recorded_payments"]
            )) == payment_total,

        "financial_order_coverage":
            len(reconciliation) == total_orders,

        "financial_order_uniqueness":
            reconciliation["order_id"].is_unique,

        "order_expected_value_reconciliation":
            decimal_sum(
                reconciliation["expected_value"]
            ) == Decimal(str(f["expected_item_value"])),

        "order_recorded_payment_reconciliation":
            decimal_sum(
                reconciliation["recorded_payment"]
            ) == payment_total,

        "order_difference_reconciliation":
            decimal_sum(
                reconciliation["payment_difference"]
            ) == expected_difference,

        "financial_summary_reconciliation":
            int(summary["total_orders"].sum())
            == total_orders
            and decimal_sum(
                summary["net_difference"]
            ) == expected_difference,

        "monthly_financial_reconciliation":
            decimal_sum(
                finance[
                    "monthly_financial_reconciliation"
                ]["net_difference"]
            ) == expected_difference,

        "financial_priority_reconciliation":
            int(
                finance["financial_review_priorities"][
                    "total_orders"
                ].sum()
            ) == total_orders
            and decimal_sum(
                finance["financial_review_priorities"][
                    "net_difference"
                ]
            ) == expected_difference
    }

    validation = pd.DataFrame([
        {
            "validation_check": name,
            "status": "PASS" if passed else "FAIL"
        }
        for name, passed in checks.items()
    ])

    validation.to_csv(
        REPORT_DIR / "advanced_batch_2_validation.csv",
        index=False
    )

    print("\nBATCH 2 VALIDATION")
    print(validation.to_string(index=False))

    passed = int(
        validation["status"].eq("PASS").sum()
    )

    print(
        f"\nValidation checks passed: "
        f"{passed}/{len(validation)}"
    )

    if not all(checks.values()):
        raise ValueError(
            "Batch 2 validation failed."
        )

    return validation


def generate_business_summary(results):

    geo = results["geographic"]
    payment = results["payment_behaviour"]
    finance = results["financial_reconciliation"]

    regional = geo["regional_market_performance"]
    trade = geo["interstate_trade"]
    map_data = geo["geographic_dashboard_data"]

    payment_methods = payment[
        "payment_method_distribution"
    ]

    p = payment["payment_overview"].iloc[0]

    f = finance["financial_overview"].iloc[0]

    reconciliation = finance[
        "order_level_reconciliation"
    ]

    matched_orders = int(
        reconciliation["reconciliation_status"]
        .eq("Reconciled").sum()
    )

    total_orders = len(reconciliation)

    interstate = trade[
        trade["route_type"] == "Interstate"
    ]

    mapped = map_data[
        map_data["mapping_status"] == "Mapped"
    ]

    credit_card = payment_methods[
        payment_methods["payment_type"]
        == "credit_card"
    ]

    metrics = {

        "states_analyzed":
            len(regional),

        "leading_customer_state":
            regional.iloc[0]["customer_state"],

        "leading_state_merchandise_value":
            regional.iloc[0]["merchandise_value"],

        "interstate_merchandise_value":
            decimal_sum(
                interstate["merchandise_value"]
            ),

        "interstate_sales_percentage":
            round(
                decimal_sum(
                    interstate["merchandise_value"]
                ) * 100 /
                decimal_sum(trade["merchandise_value"]),
                2
            ),

        "mapped_order_percentage":
            round(
                int(mapped["total_orders"].sum())
                * 100 /
                int(map_data["total_orders"].sum()),
                2
            ),

        "total_payment_transactions":
            int(p["total_payment_transactions"]),

        "total_recorded_payments":
            p["total_payment_value"],

        "leading_payment_method":
            payment_methods.iloc[0]["payment_type"],

        "credit_card_payment_value":
            decimal_sum(
                credit_card["total_payment_value"]
            ),

        "expected_item_value":
            f["expected_item_value"],

        "net_financial_difference":
            f["net_difference"],

        "absolute_financial_difference":
            decimal_sum(
                reconciliation[
                    "payment_difference"
                ].abs()
            ),

        "total_orders_reconciled":
            total_orders,

        "matched_orders":
            matched_orders,

        "orders_requiring_review":
            total_orders - matched_orders,

        "reconciliation_rate":
            round(
                matched_orders * 100 / total_orders,
                2
            ),

        "missing_financial_record_orders":
            len(finance["missing_financial_records"]),

        "payment_quality_exceptions":
            len(finance["payment_quality_exceptions"])
    }

    business_summary = pd.DataFrame([
        {"metric": key, "value": value}
        for key, value in metrics.items()
    ])

    business_summary.to_csv(
        REPORT_DIR /
        "advanced_batch_2_business_summary.csv",
        index=False
    )

    print("\n" + "=" * 70)
    print("CONSOLIDATED BUSINESS SUMMARY")
    print("=" * 70)

    print(business_summary.to_string(index=False))

    print("\nTOP 5 REGIONAL MARKETS")
    print(regional.head(5).to_string(index=False))

    print("\nPAYMENT METHOD DISTRIBUTION")
    print(payment_methods.to_string(index=False))

    print("\nFINANCIAL RECONCILIATION SUMMARY")
    print(
        finance["reconciliation_summary"]
        .to_string(index=False)
    )

    print("\nFINANCIAL REVIEW PRIORITIES")
    print(
        finance["financial_review_priorities"]
        .to_string(index=False)
    )


def run_batch_2():

    start = perf_counter()

    print("=" * 70)
    print("VELTRIX AI - ADVANCED ANALYTICS BATCH 2")
    print("=" * 70)

    engine = get_engine()

    results = {}
    summaries = []

    try:

        with engine.connect() as connection:

            for module_name, config in MODULES.items():

                module_results, module_summary = (
                    execute_module(
                        connection,
                        module_name,
                        config
                    )
                )

                results[module_name] = module_results
                summaries.extend(module_summary)

        validation = validate_batch(results)

        generate_business_summary(results)

        summary = pd.DataFrame(summaries)

        summary.to_csv(
            REPORT_DIR /
            "advanced_batch_2_execution_summary.csv",
            index=False
        )

        print("\n" + "=" * 70)
        print("FINAL BATCH SUMMARY")
        print("=" * 70)

        print(f"Modules completed: {len(MODULES)}")
        print(f"SQL queries executed: {len(summary)}")

        print(
            f"Validation checks: "
            f"{len(validation)}/{len(validation)}"
        )

        print(
            f"Total execution time: "
            f"{perf_counter() - start:.2f} seconds"
        )

        print(f"Reports directory: {REPORT_DIR}")

        print(
            "\n[SUCCESS] Advanced analytics "
            "batch 2 completed."
        )

    finally:
        engine.dispose()


if __name__ == "__main__":

    try:
        run_batch_2()

    except Exception as error:
        print(f"[ERROR] {error}")
        raise SystemExit(1)
