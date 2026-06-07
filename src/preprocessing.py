"""Preprocessing utilities for FaaS scheduling experiments."""

from __future__ import annotations

from typing import List, Tuple

import pandas as pd
from sklearn.model_selection import train_test_split


FEATURE_COLUMNS: List[str] = [
    "time_bucket", "payload_kb", "priority", "requires_gov_region", "memory_mb",
    "cpu_ms_mean", "image_size_mb", "stateful_score", "criticality",
    "historical_burstiness", "security_risk", "isolation_need", "arrival_pressure",
    "client_lat", "client_lon",
]


def create_training_table(requests: pd.DataFrame, regions: pd.DataFrame) -> pd.DataFrame:
    """Expand requests by candidate region for latency model training.

    The synthetic target estimates the latency a request would observe in each
    region before scheduler-specific queue effects. This target is used to train
    a lightweight predictor that the improved scheduler can query.
    """
    rows = []
    for _, region in regions.iterrows():
        part = requests.copy()
        r = region["region"]
        part["candidate_region"] = r
        part["region_capacity_units"] = region["capacity_units"]
        part["region_isolation_strength"] = region["isolation_strength"]
        part["region_compliance_score"] = region["compliance_score"]
        part["net_ms"] = part[f"net_ms_{r}"]
        cold_penalty = 28 + 0.42 * part["image_size_mb"] + 18 * part["stateful_score"]
        pressure_penalty = 75 * part["arrival_pressure"] / region["capacity_units"]
        compliance_penalty = (part["requires_gov_region"] == 1) * (1 - region["compliance_score"]) * 130
        isolation_penalty = (part["isolation_need"] - region["isolation_strength"]).clip(lower=0) * 90
        part["candidate_latency_ms"] = (
            part["net_ms"] + part["cpu_ms_mean"] + cold_penalty + pressure_penalty + compliance_penalty + isolation_penalty
        )
        rows.append(part)
    return pd.concat(rows, ignore_index=True)


def encode_region_features(df: pd.DataFrame) -> pd.DataFrame:
    """One-hot encode the candidate region while preserving numeric features."""
    encoded = pd.get_dummies(df, columns=["candidate_region"], drop_first=False, dtype=float)
    return encoded


def train_test_tables(candidate_table: pd.DataFrame, test_size: float = 0.25, seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Split by request identifier to avoid leaking the same request across splits."""
    request_ids = candidate_table["request_id"].drop_duplicates()
    train_ids, test_ids = train_test_split(request_ids, test_size=test_size, random_state=seed)
    return (
        candidate_table[candidate_table["request_id"].isin(train_ids)].copy(),
        candidate_table[candidate_table["request_id"].isin(test_ids)].copy(),
    )
