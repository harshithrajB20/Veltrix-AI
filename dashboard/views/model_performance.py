from dashboard.views._batch_common import *


def render():
    hero("Model Performance", "Historical baseline and advanced experiments")
    frames = []
    for label, folder in [("Baseline", ""), ("Advanced", "advanced/")]:
        d = read(
            f"reports/predictive_analytics/{folder}classification_summary.csv"
        ).copy()
        d["experiment"] = label
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    for metric in ["roc_auc", "average_precision", "precision", "recall"]:
        fig = px.bar(
            d,
            x="task",
            y=metric,
            color="experiment",
            barmode="group",
            title=metric.replace("_", " ").title(),
            template="plotly_white",
        )
        st.plotly_chart(fig, width="stretch")
    table(d, "Model comparison")
    for task in ["late_delivery", "negative_review"]:
        for label, folder in [("Baseline", ""), ("Advanced", "advanced/")]:
            imp = read(f"reports/predictive_analytics/{folder}{task}_importance.csv")
            chart(
                imp, "feature", "importance", f"{label} {task} permutation importance"
            )
            table(imp, f"{label} {task} importance data")
    st.warning(
        "High recall comes with many false positives. Permutation importance is not causal or individual explanation. Advanced results are retrospective; live advanced inference is not enabled."
    )
