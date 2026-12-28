"""Functional tests for Veltrix AI prediction models."""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]

MODEL_DIR = ROOT / "models" / "predictive_analytics"

TASKS = [
    "late_delivery",
    "negative_review",
]

FEATURES = [
    "customer_state",
    "month",
    "weekday",
    "hour",
]


@pytest.fixture(params=TASKS, scope="module")
def model_artifact(request):
    task = request.param

    path = MODEL_DIR / f"{task}.joblib"

    assert path.exists()

    artifact = joblib.load(path)

    return task, artifact


@pytest.fixture
def sample_data():
    return pd.DataFrame(
        [
            {
                "customer_state": "SP",
                "month": 8,
                "weekday": 2,
                "hour": 12,
            },
            {
                "customer_state": "RJ",
                "month": 1,
                "weekday": 0,
                "hour": 0,
            },
            {
                "customer_state": "MG",
                "month": 12,
                "weekday": 6,
                "hour": 23,
            },
        ],
        columns=FEATURES,
    )


def test_model_artifact_structure(model_artifact):
    _, artifact = model_artifact

    required = {
        "pipeline",
        "threshold",
        "features",
        "task",
    }

    assert required.issubset(artifact)


def test_model_task_consistency(model_artifact):
    task, artifact = model_artifact

    assert artifact["task"] == task


def test_model_feature_order(model_artifact):
    _, artifact = model_artifact

    assert list(artifact["features"]) == FEATURES


def test_model_threshold(model_artifact):
    _, artifact = model_artifact

    threshold = float(artifact["threshold"])

    assert np.isfinite(threshold)
    assert 0 <= threshold <= 1


def test_model_classes(model_artifact):
    _, artifact = model_artifact

    classes = set(artifact["pipeline"].classes_)

    assert classes == {0, 1}


def test_prediction_shape(model_artifact, sample_data):
    _, artifact = model_artifact

    probabilities = artifact["pipeline"].predict_proba(sample_data)

    assert probabilities.shape == (3, 2)


def test_probability_range(model_artifact, sample_data):
    _, artifact = model_artifact

    probabilities = artifact["pipeline"].predict_proba(sample_data)

    assert np.isfinite(probabilities).all()
    assert (probabilities >= 0).all()
    assert (probabilities <= 1).all()


def test_probability_sum(model_artifact, sample_data):
    _, artifact = model_artifact

    probabilities = artifact["pipeline"].predict_proba(sample_data)

    assert np.allclose(
        probabilities.sum(axis=1),
        1.0,
    )


def test_prediction_consistency(
    model_artifact,
    sample_data,
):
    _, artifact = model_artifact

    pipeline = artifact["pipeline"]

    first = pipeline.predict_proba(sample_data)
    second = pipeline.predict_proba(sample_data)

    assert np.allclose(first, second)


def test_all_brazilian_states(model_artifact):
    _, artifact = model_artifact

    states = [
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
    ]

    data = pd.DataFrame(
        {
            "customer_state": states,
            "month": 8,
            "weekday": 2,
            "hour": 12,
        },
        columns=FEATURES,
    )

    probabilities = artifact["pipeline"].predict_proba(data)

    assert probabilities.shape == (27, 2)
    assert np.isfinite(probabilities).all()


@pytest.mark.parametrize(
    "page,task",
    [
        ("AI Delivery Risk", "late_delivery"),
        ("AI Review Risk", "negative_review"),
    ],
)
def test_prediction_form(page, task):
    app = AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=120,
    )

    app.run()

    app.sidebar.radio[0].set_value(page).run()

    assert len(app.exception) == 0
    assert len(app.error) == 0

    app.selectbox[0].set_value("SP")
    app.number_input[0].set_value(12)

    submit = next(
        button for button in app.button if button.label == "Calculate experimental risk"
    )

    submit.click().run()

    assert len(app.exception) == 0
    assert len(app.error) == 0

    metric = next(metric for metric in app.metric if metric.label == "Model score")

    artifact = joblib.load(MODEL_DIR / f"{task}.joblib")

    purchase_date = app.date_input[0].value

    frame = pd.DataFrame(
        [
            {
                "customer_state": "SP",
                "month": purchase_date.month,
                "weekday": purchase_date.weekday(),
                "hour": 12,
            }
        ],
        columns=FEATURES,
    )

    pipeline = artifact["pipeline"]

    positive_index = list(pipeline.classes_).index(1)

    expected_score = pipeline.predict_proba(frame)[0, positive_index]

    assert metric.value == f"{expected_score:.2%}"

    expected_status = (
        "Flagged for review"
        if expected_score >= artifact["threshold"]
        else "Not flagged by model"
    )

    assert any(expected_status in str(item.value) for item in app.markdown)
