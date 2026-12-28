import math
from datetime import date

import joblib

from dashboard.views._batch_common import *


@st.cache_resource
def artifact(task):
    return joblib.load(ROOT / "models" / "predictive_analytics" / f"{task}.joblib")


def risk(task, title):
    hero(title, "Experimental baseline purchase-time classifier")
    st.warning(
        "Historical model with low test precision. Scores are not calibrated probabilities. Do not use for automatic decisions."
    )
    report = read(f"reports/predictive_analytics/{task}_test.csv")
    table(report, "Historical test metrics")
    a = artifact(task)
    expected = ["customer_state", "month", "weekday", "hour"]
    if list(a["features"]) != expected or a["task"] != task:
        st.error("Unexpected model schema; prediction disabled.")
        return
    with st.form(task):
        state = st.selectbox(
            "Customer state",
            [
                "AC",
                "AL",
                "AP",
                "AM",
                "BA",
                "CE",
                "DF",
                "ES",
                "GO",
                "MA",
                "MT",
                "MS",
                "MG",
                "PA",
                "PB",
                "PR",
                "PE",
                "PI",
                "RJ",
                "RN",
                "RS",
                "RO",
                "RR",
                "SC",
                "SP",
                "SE",
                "TO",
            ],
            index=24,
        )
        day = st.date_input("Purchase date", value=date(2018, 8, 1))
        hour = st.number_input("Purchase hour (0-23)", 0, 23, 12)
        submit = st.form_submit_button("Calculate experimental risk")
    if submit:
        frame = pd.DataFrame(
            [
                {
                    "customer_state": state,
                    "month": day.month,
                    "weekday": day.weekday(),
                    "hour": hour,
                }
            ],
            columns=expected,
        )
        pipe = a["pipeline"]
        classes = list(pipe.classes_)
        score = float(pipe.predict_proba(frame)[0, classes.index(1)])
        threshold = float(a["threshold"])
        if not math.isfinite(score) or not 0 <= score <= 1 or not 0 <= threshold <= 1:
            raise ValueError("Invalid model output")
        st.metric("Model score", f"{score:.2%}")
        st.write(f"Saved threshold: {threshold:.2%}")
        st.write("Flagged for review" if score >= threshold else "Not flagged by model")
    st.caption("Only locally trusted project joblib artifacts should be loaded.")
