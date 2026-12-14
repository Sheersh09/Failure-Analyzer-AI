"""Create the synthetic dataset (7,000 projects).  Run from the repo root:

    python -m ml.generate_dataset

Each row is one project described by the same fields as the project form. The label
`risk_score` (0-100, higher = riskier) comes from the risk formula in this file.
"""
from pathlib import Path

import numpy as np
import pandas as pd

N_PROJECTS = 7000
SEED = 42
DATASET_PATH = Path(__file__).resolve().parent / "dataset.csv"

INPUT_FIELDS = ["budget", "runway_months", "target_launch_months", "team_size",
                "roles_covered_count", "founder_commitment", "current_stage",
                "num_competitors", "business_model", "geographic_scope"]

# ------------------------------------------------------------------------------------
# RISK FORMULA: six factors, each 0 (very safe) to 100 (very risky), then a weighted
# average. Change a number here, regenerate the dataset, retrain.
# ------------------------------------------------------------------------------------
STAGE_RISK = {"Idea": 85, "Prototype": 65, "MVP": 45, "Live": 25, "Revenue": 10}
COMMITMENT_RISK = {"Full-time": 15, "Part-time": 55, "Student": 65}
MODEL_RISK = {"Subscription": 30, "One-time sale": 45, "Freemium": 55,
              "Free with ads": 65, "Marketplace": 70, "Not decided": 85}
SCOPE_RISK = {"City": 20, "Region / State": 35, "Country": 55, "Global": 75}
ROLES_RISK = {0: 90, 1: 75, 2: 55, 3: 35, 4: 15}   # roles covered out of 4

WEIGHTS = {"runway": 0.25,   # can the money last until launch?
           "budget": 0.10,   # money per team member
           "team": 0.25,     # team size, roles covered, founder commitment
           "stage": 0.15,    # how far along the project is
           "market": 0.15,   # competition + business model
           "scope": 0.10}    # how ambitious the geographic reach is

LEVEL_CUTOFFS = (40, 55, 70)   # low < 40 <= moderate < 55 <= high < 70 <= critical


def risk_score(p):
    """p has the ten INPUT_FIELDS. Returns 0-100."""
    ratio = p["runway_months"] / p["target_launch_months"]          # runway vs launch
    runway = 10 if ratio >= 1.5 else 30 if ratio >= 1.0 else 55 if ratio >= 0.75 else 75 if ratio >= 0.5 else 95

    per_person = p["budget"] / p["team_size"]                        # budget per member (INR-scale)
    budget = 100 if p["budget"] <= 0 else 15 if per_person >= 100_000 else 40 if per_person >= 50_000 else 65 if per_person >= 20_000 else 90

    size = 80 if p["team_size"] == 1 else 60 if p["team_size"] == 2 else 35 if p["team_size"] <= 5 else 25
    team = (size + ROLES_RISK[int(p["roles_covered_count"])] + COMMITMENT_RISK[p["founder_commitment"]]) / 3

    n = p["num_competitors"]            # zero competitors is not safe: it usually means an unproven market
    competition = 45 if n == 0 else 30 if n <= 2 else 55 if n <= 5 else 80
    market = (competition + MODEL_RISK[p["business_model"]]) / 2

    parts = {"runway": runway, "budget": budget, "team": team,
             "stage": STAGE_RISK[p["current_stage"]], "market": market,
             "scope": SCOPE_RISK[p["geographic_scope"]]}
    return round(sum(WEIGHTS[k] * v for k, v in parts.items()), 2)


def risk_level(score):
    low, moderate, high = LEVEL_CUTOFFS
    return "low" if score < low else "moderate" if score < moderate else "high" if score < high else "critical"


def generate(n=N_PROJECTS, seed=SEED):
    rng = np.random.default_rng(seed)
    # Hidden "quality" per project: strong projects tend to be strong across fields.
    # Without it, independent random fields average out to the middle and no project
    # ever scores very low or very high.
    quality = rng.normal(0, 1, n)

    def pick_ordered(options_worst_to_best, center, slope, spread):
        idx = np.rint(center + slope * quality + rng.normal(0, spread, n))
        return np.array(options_worst_to_best)[np.clip(idx, 0, len(options_worst_to_best) - 1).astype(int)]

    team_size = np.clip(np.rint(3.5 + 1.5 * quality + rng.normal(0, 1.5, n)), 1, 8).astype(int)
    roles = np.minimum(team_size, np.clip(np.rint(2 + quality + rng.normal(0, 0.9, n)), 0, 4)).astype(int)
    budget = np.round(rng.lognormal(np.log(200_000) + 0.6 * quality, 0.8), -3)
    budget[rng.random(n) < 0.06] = 0   # some projects have no budget

    df = pd.DataFrame({
        "budget": budget.clip(0, 10_000_000),
        "runway_months": np.clip(np.rint(10 + 5 * quality + rng.normal(0, 4, n)), 0, 24).astype(int),
        "target_launch_months": rng.integers(1, 19, n),
        "team_size": team_size,
        "roles_covered_count": roles,
        "founder_commitment": pick_ordered(["Student", "Part-time", "Full-time"], 1.0, 0.7, 0.8),
        "current_stage": pick_ordered(["Idea", "Prototype", "MVP", "Live", "Revenue"], 1.5, 1.0, 1.0),
        "num_competitors": np.clip(rng.poisson(3, n), 0, 12),
        "business_model": rng.choice(list(MODEL_RISK), n),
        "geographic_scope": rng.choice(list(SCOPE_RISK), n),
    })[INPUT_FIELDS]
    df["risk_score"] = df.apply(risk_score, axis=1)
    df["risk_level"] = df["risk_score"].apply(risk_level)
    return df


if __name__ == "__main__":
    data = generate()
    data.to_csv(DATASET_PATH, index=False)
    print(f"Saved {len(data)} projects to {DATASET_PATH}")
    print(data["risk_score"].describe().round(1).to_string())
    print(data["risk_level"].value_counts().reindex(["low", "moderate", "high", "critical"]).to_string())
