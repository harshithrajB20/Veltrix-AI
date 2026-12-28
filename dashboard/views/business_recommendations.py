from dashboard.views._batch_common import *


def render():
    hero("Business Recommendations", "Evidence-based hypotheses and success metrics")
    d = read("reports/analytics/final_sql/business_recommendations.csv")
    priorities = st.multiselect(
        "Priority",
        d.priority.dropna().unique().tolist(),
        default=d.priority.dropna().unique().tolist(),
    )
    d = d[d.priority.isin(priorities)]
    for r in d.itertuples():
        with st.container(border=True):
            st.subheader(f"{r.priority} | {r.business_area}")
            st.write(r.finding)
            st.write(r.recommendation)
            st.caption(f"Success metric: {r.success_metric}")
    table(d, "Business recommendations")
    st.info("Recommendations are proposals, not measured intervention outcomes.")
