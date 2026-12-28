from dashboard.views._batch_common import *


def render():
    hero("About Veltrix AI", "Retail and operational intelligence portfolio project")
    st.markdown("""### Architecture
Historical e-commerce data → Python preprocessing → SQL analytics → CSV reports → Power BI and Streamlit.

Predictive experiments use chronological splits and saved scikit-learn pipelines.

### Limitations
Historical Brazilian data, varying report populations, experimental models and no live business integration.""")
    table(read("reports/analytics/dataset_coverage.csv"), "Dataset coverage")
    table(read("reports/validation_report.csv"), "Data validation")
    st.markdown("[Project repository](https://github.com/harshithrajB20/Veltrix-AI)")
