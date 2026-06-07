"""Improved scheduler: predictive, isolation-aware, and resilience-aware."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.metrics import mean_absolute_error

from src.baseline import RegionState
from src.preprocessing import FEATURE_COLUMNS


@dataclass
class LatencyPredictor:
    """Wrapper around a lightweight scikit-learn regression model."""
    model: Pipeline
    mae_ms: float


def train_latency_predictor(train_table: pd.DataFrame, test_table: pd.DataFrame) -> LatencyPredictor:
    """Train a latency predictor over request-region candidates."""
    feature_cols = FEATURE_COLUMNS + [
        "candidate_region", "region_capacity_units", "region_isolation_strength",
        "region_compliance_score", "net_ms",
    ]
    categorical = ["candidate_region"]
    numeric = [c for c in feature_cols if c not in categorical]
    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
            ("num", "passthrough", numeric),
        ]
    )
    regressor = RandomForestRegressor(
        n_estimators=40,
        max_depth=12,
        min_samples_leaf=5,
        random_state=42,
        n_jobs=-1,
    )
    model = Pipeline([("preprocess", preprocessor), ("rf", regressor)])
    model.fit(train_table[feature_cols], train_table["candidate_latency_ms"])
    pred = model.predict(test_table[feature_cols])
    mae = mean_absolute_error(test_table["candidate_latency_ms"], pred)
    return LatencyPredictor(model=model, mae_ms=float(mae))


def _candidate_rows(row: pd.Series, regions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, region in regions.iterrows():
        candidate = {c: row[c] for c in FEATURE_COLUMNS}
        r = region["region"]
        candidate.update({
            "request_id": row["request_id"],
            "function_id": row["function_id"],
            "deadline_ms": row["deadline_ms"],
            "candidate_region": r,
            "region_capacity_units": region["capacity_units"],
            "region_isolation_strength": region["isolation_strength"],
            "region_compliance_score": region["compliance_score"],
            "base_cost": region["base_cost"],
            "net_ms": row[f"net_ms_{r}"],
        })
        rows.append(candidate)
    return pd.DataFrame(rows)


def simulate_predictive_scheduler(requests: pd.DataFrame, regions: pd.DataFrame, predictor: LatencyPredictor) -> pd.DataFrame:
    """Simulate an improved scheduler.

    The scheduler scores each region using predicted latency, current load,
    warm-container availability, isolation fit, compliance, and a small cost term.
    It is not an industry-grade autoscaler; it is a compact, reproducible research
    prototype for evaluating a specific scheduling hypothesis.
    """
    state = RegionState.from_regions(regions)
    region_meta = regions.set_index("region").to_dict("index")
    feature_cols = FEATURE_COLUMNS + [
        "candidate_region", "region_capacity_units", "region_isolation_strength",
        "region_compliance_score", "net_ms",
    ]
    rows: List[dict] = []
    last_bucket = None

    for _, row in requests.sort_values("time_bucket").iterrows():
        if last_bucket is None or row["time_bucket"] != last_bucket:
            state.decay()
            last_bucket = row["time_bucket"]

        candidates = _candidate_rows(row, regions)
        candidates["predicted_latency_ms"] = predictor.model.predict(candidates[feature_cols])
        scores = []
        for _, cand in candidates.iterrows():
            r = cand["candidate_region"]
            warm_bonus = 28 if row["function_id"] in state.warm_functions[r] else 0
            load_penalty = 80 * state.load[r] / cand["region_capacity_units"]
            isolation_gap = max(0.0, row["isolation_need"] - cand["region_isolation_strength"])
            isolation_penalty = 145 * isolation_gap * (1 + state.load[r])
            compliance_penalty = 500 if (row["requires_gov_region"] == 1 and cand["region_compliance_score"] < 0.9) else 0
            resilience_penalty = 45 * max(0.0, state.load[r] - 0.72) ** 2
            cost_penalty = 6 * cand["base_cost"] * row["memory_mb"] / 512
            score = cand["predicted_latency_ms"] + load_penalty + isolation_penalty + compliance_penalty + resilience_penalty + cost_penalty - warm_bonus
            scores.append(score)
        candidates["score"] = scores
        chosen = candidates.sort_values("score").iloc[0]
        region = chosen["candidate_region"]
        meta = region_meta[region]
        is_cold = row["function_id"] not in state.warm_functions[region]
        cold_ms = (24 + 0.36 * row["image_size_mb"] + 16 * row["stateful_score"]) if is_cold else 0.0
        queue_ms = 48 * state.load[region] / meta["capacity_units"]
        isolation_gap = max(0.0, row["isolation_need"] - meta["isolation_strength"])
        interference_ms = isolation_gap * (22 + 42 * state.load[region])
        jitter = 3.0 * np.sin(row["time_bucket"] / 13.0)
        latency = row[f"net_ms_{region}"] + row["cpu_ms_mean"] + cold_ms + queue_ms + interference_ms + jitter
        violation = int(isolation_gap > 0.18 and state.load[region] > 0.65)
        state.update(region, row["function_id"], amount=float(row["cpu_ms_mean"] / 360 + row["payload_kb"] / 1100))
        rows.append({
            "request_id": row["request_id"],
            "method": "predictive_isolation_scheduler",
            "assigned_region": region,
            "latency_ms": float(latency),
            "cold_start": int(is_cold),
            "deadline_miss": int(latency > row["deadline_ms"]),
            "isolation_violation": violation,
            "cost_proxy": float(meta["base_cost"] * (row["memory_mb"] / 512) * (latency / 1000)),
        })
    return pd.DataFrame(rows)
