from dashboard.views._batch_common import *


def render():
    hero("Sales Forecasting", "Historical one-step forecasting experiment")
    cards(
        read("reports/predictive_analytics/next_month_forecast.csv"),
        [("forecast", "Historical next-month estimate", "money")],
    )
    d0 = read("reports/predictive_analytics/forecast_backtest.csv")
    chart(
        d0, "month", "forecast", "Backtest forecasts by method", "line", "method", None
    )
    table(d0, "Backtest forecasts by method")
    d1 = read("reports/predictive_analytics/forecast_backtest.csv")
    chart(
        d1,
        "month",
        "absolute_error",
        "Backtest absolute errors",
        "line",
        "method",
        None,
    )
    table(d1, "Backtest absolute errors")
    d2 = read("reports/predictive_analytics/forecast_metrics.csv")
    chart(d2, "method", "test", "Test mean absolute error", "bar", None, None)
    table(d2, "Test mean absolute error")
    d3 = read("reports/predictive_analytics/forecast_metrics.csv")
    chart(
        d3, "method", "validation", "Validation mean absolute error", "bar", None, None
    )
    table(d3, "Validation mean absolute error")
    st.info(
        "Forecast target is September 2018, not a current or future business forecast. Method selection used validation MAE."
    )
    d = read("reports/predictive_analytics/forecast_backtest.csv")
    method = st.selectbox("Backtest method", d.method.unique().tolist())
    d = d[d.method.eq(method)].sort_values("month")
    fig = px.line(
        d,
        x="month",
        y=["actual", "forecast"],
        markers=True,
        title="Actual vs forecast",
        template="plotly_white",
    )
    st.plotly_chart(fig, width="stretch")
    table(
        read("reports/predictive_analytics/next_month_forecast.csv"),
        "Historical forecast target",
    )
