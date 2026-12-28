from dashboard.views._batch_common import *


def render():
    hero("RFM Customer Segmentation", "Historical customer profiles and clustering")
    d0 = read("reports/eda_segmentation/segment_summary.csv")
    chart(d0, "segment", "customers", "Segment population", "bar", None, None)
    table(d0, "Segment population")
    d1 = read("reports/eda_segmentation/segment_summary.csv")
    chart(
        d1, "segment", "total_monetary", "Segment merchandise value", "bar", None, None
    )
    table(d1, "Segment merchandise value")
    d2 = read("reports/eda_segmentation/segment_summary.csv")
    chart(d2, "segment", "avg_recency", "Average recency in days", "bar", None, None)
    table(d2, "Average recency in days")
    d3 = read("reports/eda_segmentation/segment_summary.csv")
    chart(d3, "segment", "avg_frequency", "Average frequency", "bar", None, None)
    table(d3, "Average frequency")
    d4 = read("reports/eda_segmentation/cluster_profiles.csv")
    chart(d4, "cluster", "customers", "Cluster population", "bar", None, None)
    table(d4, "Cluster population")
    d5 = read("reports/eda_segmentation/cluster_evaluation.csv")
    chart(d5, "k", "silhouette", "Silhouette evaluation", "line", None, None)
    table(d5, "Silhouette evaluation")
    st.info(
        "RFM segments and statistical clusters are distinct. Recommended actions in the segment tables are hypotheses to test."
    )
