from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.database import get_db
from backend.routers import projects


@pytest.fixture
def ml_api():
    project = SimpleNamespace(id=3, project_name="ML API test")
    db = Mock()
    db.query.return_value.filter.return_value.first.return_value = project

    app = FastAPI()
    app.include_router(projects.router)

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db

    with TestClient(app) as client:
        yield client, db, project

    app.dependency_overrides.clear()


def test_ml_risk_returns_prediction_without_database_writes(
    ml_api, monkeypatch
):
    client, db, project = ml_api
    prediction = {
        "risk_score": 40.8,
        "risk_level": "moderate",
        "model": "Gradient Boosting",
    }
    predictor = Mock(return_value=prediction)
    monkeypatch.setattr(projects, "predict_project_risk", predictor)

    response = client.get("/projects/3/ml-risk")

    assert response.status_code == 200
    assert response.json() == prediction
    predictor.assert_called_once_with(project)
    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_ml_risk_missing_project_does_not_call_model(
    ml_api, monkeypatch
):
    client, db, _ = ml_api
    db.query.return_value.filter.return_value.first.return_value = None
    predictor = Mock()
    monkeypatch.setattr(projects, "predict_project_risk", predictor)

    response = client.get("/projects/999999/ml-risk")

    assert response.status_code == 404
    assert response.json() == {"detail": "Project not found"}
    predictor.assert_not_called()


@pytest.mark.parametrize(
    "error, expected_status, expected_detail",
    [
        (
            FileNotFoundError("Private model path"),
            503,
            "ML risk model is unavailable.",
        ),
        (
            RuntimeError("Private internal error"),
            500,
            "ML risk prediction could not be generated.",
        ),
    ],
)
def test_ml_risk_handles_model_errors(
    ml_api, monkeypatch, error, expected_status, expected_detail
):
    client, db, _ = ml_api
    predictor = Mock(side_effect=error)
    monkeypatch.setattr(projects, "predict_project_risk", predictor)

    response = client.get("/projects/3/ml-risk")

    assert response.status_code == expected_status
    assert response.json() == {"detail": expected_detail}
    db.commit.assert_not_called()