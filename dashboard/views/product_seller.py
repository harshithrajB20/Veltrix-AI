from dashboard.views._batch_common import *


def render():
    hero(
        "Product & Seller Intelligence", "Category performance and seller concentration"
    )
    d0 = read("reports/analytics/product_category/category_performance_overview.csv")
    chart(
        d0, "category", "merchandise_value", "Top categories by sales", "bar", None, 15
    )
    table(d0, "Top categories by sales")
    d1 = read("reports/analytics/product_category/category_pareto_analysis.csv")
    chart(
        d1,
        "category_rank",
        "cumulative_sales_percentage",
        "Category Pareto curve",
        "line",
        None,
        None,
    )
    table(d1, "Category Pareto curve")
    d2 = read("reports/analytics/product_category/top_100_products.csv")
    chart(d2, "product_rank", "merchandise_value", "Top products", "bar", None, 20)
    table(d2, "Top products")
    d3 = read("reports/analytics/seller_performance/top_100_sellers.csv")
    chart(d3, "seller_rank", "merchandise_value", "Top sellers", "bar", None, 20)
    table(d3, "Top sellers")
    d4 = read("reports/analytics/seller_performance/seller_geographic_performance.csv")
    chart(d4, "seller_state", "merchandise_value", "Seller geography", "bar", None, 15)
    table(d4, "Seller geography")
    d5 = read("reports/analytics/seller_performance/seller_sales_concentration.csv")
    chart(
        d5,
        "seller_rank",
        "cumulative_share",
        "Seller concentration",
        "line",
        None,
        None,
    )
    table(d5, "Seller concentration")
    d6 = read("reports/analytics/product_category/product_catalogue_utilization.csv")
    chart(
        d6,
        "category",
        "catalogue_utilization_rate",
        "Catalogue utilization",
        "bar",
        None,
        20,
    )
    table(d6, "Catalogue utilization")
    st.info(
        "Order counts across categories or sellers may overlap; do not sum them as unique orders."
    )
