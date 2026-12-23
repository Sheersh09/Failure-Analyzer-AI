from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ml.generate_dataset import (DATASET_PATH, INPUT_FIELDS, MODEL_RISK, SEED, risk_level)

MODEL_PATH = Path(__file__).resolve().parent / "risk_model.joblib"

# Ordered categories become ranks the model can use.
STAGE_RANK = {s: i for i, s in enumerate(["Idea", "Prototype", "MVP", "Live", "Revenue"])}
COMMITMENT_RANK = {s: i for i, s in enumerate(["Student", "Part-time", "Full-time"])}
SCOPE_RANK = {s: i for i, s in enumerate(["City", "Region / State", "Country", "Global"])}
MODEL_RANK = {s: i for i, s in enumerate(sorted(MODEL_RISK, key=MODEL_RISK.get))}  # pyright: ignore[reportCallIssue]

FEATURES = ["log_budget", "runway_months", "target_launch_months", "runway_launch_ratio",
            "team_size", "budget_per_person", "roles_covered_count", "num_competitors",
            "stage_rank", "commitment_rank", "scope_rank", "model_rank"]


def make_features(df):
    """Project inputs -> model features. Blank inputs stay NaN; the model pipeline
    fills them with the typical value seen in training, so a blank never causes an error."""
    num = lambda col: pd.to_numeric(df[col], errors="coerce").astype(float)
    out = pd.DataFrame(index=df.index)
    out["log_budget"] = np.log1p(num("budget"))
    out["runway_months"] = num("runway_months")
    out["target_launch_months"] = num("target_launch_months")
    out["runway_launch_ratio"] = num("runway_months") / num("target_launch_months")
    out["team_size"] = num("team_size")
    out["budget_per_person"] = num("budget") / num("team_size")
    out["roles_covered_count"] = num("roles_covered_count")
    out["num_competitors"] = num("num_competitors")
    out["stage_rank"] = df["current_stage"].map(STAGE_RANK).astype(float)
    out["commitment_rank"] = df["founder_commitment"].map(COMMITMENT_RANK).astype(float)
    out["scope_rank"] = df["geographic_scope"].map(SCOPE_RANK).astype(float)
    out["model_rank"] = df["business_model"].map(MODEL_RANK).astype(float)
    return out[FEATURES]


def candidates():
    fill = lambda: SimpleImputer(strategy="median")   # typical value for any blank input
    return {
        "Linear Regression": make_pipeline(fill(), StandardScaler(), LinearRegression()),
        "Random Forest": make_pipeline(fill(), RandomForestRegressor(
            n_estimators=200, min_samples_leaf=2, random_state=SEED, n_jobs=-1)),
        "Gradient Boosting": make_pipeline(fill(), GradientBoostingRegressor(
            n_estimators=300, learning_rate=0.08, max_depth=3, random_state=SEED)),
    }


if __name__ == "__main__":
    df = pd.read_csv(DATASET_PATH)
    X, y = make_features(df[INPUT_FIELDS]), df["risk_score"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=SEED, stratify=df["risk_level"])
    true_levels = y_test.apply(risk_level)
    print(f"Training on {len(X_train)} projects, testing on {len(X_test)}\n")

    results, fitted = {}, {}
    print(f"{'algorithm':20s} {'error (points)':>15s} {'R2':>7s} {'level accuracy':>15s}")
    for name, model in candidates().items():
        model.fit(X_train, y_train)
        pred = np.clip(model.predict(X_test), 0, 100)
        results[name] = {"mae": round(float(mean_absolute_error(y_test, pred)), 3),
                         "r2": round(float(r2_score(y_test, pred)), 4),
                         "level_accuracy": round(float(np.mean([risk_level(p) == t for p, t in zip(pred, true_levels)])), 4)}
        fitted[name] = model
        print(f"{name:20s} {results[name]['mae']:>15.2f} {results[name]['r2']:>7.3f} {results[name]['level_accuracy']:>15.1%}")

    best = min(results, key=lambda n: results[n]["mae"])
    print(f"\nBest (lowest error): {best}")
    joblib.dump({"model": fitted[best], "model_name": best, "features": FEATURES,
                 "metrics": results, "sklearn_version": sklearn.__version__}, MODEL_PATH)
    print(f"Saved to {MODEL_PATH}")
