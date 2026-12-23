"""Predict a project's risk score.  Your teammates call one function:

    from backend.services.ml_service import predict_project_risk
    predict_project_risk(project)     # a Project row or a dict with the form's field names
    # -> {"risk_score": 52.3, "risk_level": "high", "model": "Gradient Boosting"}

Blank / "Not known yet" fields never cause an error: they are filled with the typical
value from the training data (so a project with many blanks lands near the middle).
"""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from ml.generate_dataset import INPUT_FIELDS, risk_level
from ml.train_model import MODEL_PATH, make_features

ROLES = {"Engineering", "Domain", "Sales/Marketing", "Operations"}
_bundle = None


def _load():
    global _bundle
    if _bundle is None:
        if not Path(MODEL_PATH).exists():
            raise FileNotFoundError(
                f"{MODEL_PATH} not found. Run: python -m ml.generate_dataset && python -m ml.train_model")
        _bundle = joblib.load(MODEL_PATH)
    return _bundle


def _get(project, name):
    return project.get(name) if isinstance(project, dict) else getattr(project, name, None)


def project_to_inputs(project):
    """Project form fields -> the ten model inputs (None = blank)."""
    inputs = dict.fromkeys(INPUT_FIELDS)
    if _get(project, "budget_status") == "None":
        inputs["budget"] = 0                                  # "no budget" is a real zero
    elif _get(project, "budget") is not None:
        inputs["budget"] = _get(project, "budget")
    for field in ("runway_months", "target_launch_months", "team_size"):
        inputs[field] = _get(project, field)
    roles = _get(project, "team_roles_covered")
    if isinstance(roles, list):
        inputs["roles_covered_count"] = len(ROLES & set(roles))
    competitors = _get(project, "known_competitors")
    status = _get(project, "competitors_status")
    if status == "none":
        inputs["num_competitors"] = 0                         # "none" is real; "unknown" stays blank
    elif status == "provided" and isinstance(competitors, list):
        inputs["num_competitors"] = len(competitors)
    for field in ("founder_commitment", "current_stage", "business_model", "geographic_scope"):
        value = _get(project, field)
        inputs[field] = None if value in (None, "Not known yet") else value
    return inputs


def predict_project_risk(project):
    bundle = _load()
    row = pd.DataFrame([project_to_inputs(project)], columns=INPUT_FIELDS)
    score = float(np.clip(bundle["model"].predict(make_features(row))[0], 0, 100))
    return {"risk_score": round(score, 1), "risk_level": risk_level(score), "model": bundle["model_name"]}


if __name__ == "__main__":
    strong = dict(budget=1_500_000, runway_months=24, target_launch_months=6, team_size=5,
                  team_roles_covered=["Engineering", "Domain", "Sales/Marketing", "Operations"],
                  founder_commitment="Full-time", current_stage="Revenue", competitors_status="provided",
                  known_competitors=["A", "B"], business_model="Subscription", geographic_scope="City")
    weak = dict(budget=0, budget_status="None", runway_months=1, target_launch_months=12, team_size=1,
                team_roles_covered=[], founder_commitment="Student", current_stage="Idea",
                competitors_status="provided", known_competitors=list("ABCDEFG"),
                business_model="Not decided", geographic_scope="Global")
    for label, project in [("strong project", strong), ("weak project", weak),
                           ("only stage known", {"current_stage": "MVP"}), ("nothing filled in", {})]:
        print(f"{label:18s}", predict_project_risk(project))
