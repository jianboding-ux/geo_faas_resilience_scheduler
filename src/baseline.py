"""Baseline schedulers for geo-distributed FaaS placement."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

import numpy as np
import pandas as pd


@dataclass
class RegionState:
    """Mutable simulation state for warm containers and regional load."""
    load: Dict[str, float]
    warm_functions: Dict[str, set] = field(default_factory=dict)

    @classmethod
    def from_regions(cls, regions: pd.DataFrame) -> "RegionState":
        return cls(load={r: 0.0 for r in regions["region"]}, warm_functions={r: set() for r in regions["region"]})

    def decay(self) -> None:
        for r in self.load:
            self.load[r] *= 0.88

    def update(self, region: str, function_id: str, amount: float) -> None:
        self.load[region] += amount
        self.warm_functions[region].add(function_id)


def nearest_compliant_region(row: pd.Series, regions: pd.DataFrame) -> str:
    """Choose the closest region that satisfies a minimal compliance constraint."""
    candidate_regions = regions.copy()
    if row["requires_gov_region"] == 1:
        candidate_regions = candidate_regions[candidate_regions["compliance_score"] >= 0.9]
    best_region = min(candidate_regions["region"], key=lambda r: row[f"net_ms_{r}"])
    return best_region


def simulate_baseline(requests: pd.DataFrame, regions: pd.DataFrame) -> pd.DataFrame:
    """Simulate a simple nearest-compliant scheduler.

    This baseline reflects a common heuristic: route to the closest acceptable
    region without explicitly modeling cold starts or multi-tenant interference.
    """
    state = RegionState.from_regions(regions)
    region_meta = regions.set_index("region").to_dict("index")
    rows: List[dict] = []
    last_bucket = None

    for _, row in requests.sort_values("time_bucket").iterrows():
        if last_bucket is None or row["time_bucket"] != last_bucket:
            state.decay()
            last_bucket = row["time_bucket"]

        region = nearest_compliant_region(row, regions)
        meta = region_meta[region]
        is_cold = row["function_id"] not in state.warm_functions[region]
        cold_ms = (32 + 0.48 * row["image_size_mb"] + 22 * row["stateful_score"]) if is_cold else 0.0
        queue_ms = 65 * state.load[region] / meta["capacity_units"]
        isolation_gap = max(0.0, row["isolation_need"] - meta["isolation_strength"])
        interference_ms = isolation_gap * (35 + 70 * state.load[region])
        latency = row[f"net_ms_{region}"] + row["cpu_ms_mean"] + cold_ms + queue_ms + interference_ms
        violation = int(isolation_gap > 0.18 and state.load[region] > 0.55)
        state.update(region, row["function_id"], amount=float(row["cpu_ms_mean"] / 310 + row["payload_kb"] / 900))
        rows.append({
            "request_id": row["request_id"],
            "method": "nearest_compliant_baseline",
            "assigned_region": region,
            "latency_ms": float(latency),
            "cold_start": int(is_cold),
            "deadline_miss": int(latency > row["deadline_ms"]),
            "isolation_violation": violation,
            "cost_proxy": float(meta["base_cost"] * (row["memory_mb"] / 512) * (latency / 1000)),
        })
    return pd.DataFrame(rows)
