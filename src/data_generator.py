"""Synthetic workload generator for geo-distributed FaaS scheduling.

The generator creates invocation traces, function metadata, tenant risk profiles,
and region state. Values are synthetic but designed to reflect common serverless
phenomena: bursty arrivals, cold starts, multi-tenant interference, geo latency,
and temporary regional stress.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class GeneratorConfig:
    n_requests: int = 6000
    n_functions: int = 40
    n_tenants: int = 18
    seed: int = 42


REGIONS = ["us-east", "us-west", "us-central", "us-gov-sim"]


def _region_coordinates() -> Dict[str, Tuple[float, float]]:
    return {
        "us-east": (39.0, -77.0),
        "us-west": (37.0, -122.0),
        "us-central": (41.0, -93.0),
        "us-gov-sim": (38.9, -77.1),
    }


def _client_coordinates(rng: np.random.Generator, n: int) -> pd.DataFrame:
    hubs = np.array([
        [40.7, -74.0],   # northeast
        [34.0, -118.2],  # west coast
        [41.9, -87.6],   # midwest
        [32.8, -96.8],   # south central
        [47.6, -122.3],  # northwest
    ])
    hub_ids = rng.choice(len(hubs), size=n, p=[0.30, 0.22, 0.18, 0.18, 0.12])
    noise = rng.normal(0, [2.0, 3.0], size=(n, 2))
    coords = hubs[hub_ids] + noise
    return pd.DataFrame({"client_lat": coords[:, 0], "client_lon": coords[:, 1]})


def _distance_ms(lat: np.ndarray, lon: np.ndarray, region: str) -> np.ndarray:
    rlat, rlon = _region_coordinates()[region]
    dist = np.sqrt((lat - rlat) ** 2 + (lon - rlon) ** 2)
    return 8.0 + dist * 3.2


def generate_synthetic_data(config: GeneratorConfig = GeneratorConfig()) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return invocation, function, and region datasets.

    The returned request table includes the latent best region and outcome fields
    only for offline evaluation. Scheduling methods should only use the feature
    columns plus current simulated capacity state.
    """
    rng = np.random.default_rng(config.seed)

    functions = pd.DataFrame({
        "function_id": [f"fn_{i:03d}" for i in range(config.n_functions)],
        "memory_mb": rng.choice([128, 256, 512, 1024, 2048], config.n_functions, p=[.18, .28, .28, .18, .08]),
        "cpu_ms_mean": rng.uniform(20, 260, config.n_functions).round(2),
        "image_size_mb": rng.uniform(5, 180, config.n_functions).round(2),
        "stateful_score": rng.beta(2, 5, config.n_functions).round(3),
        "criticality": rng.choice([1, 2, 3], config.n_functions, p=[.45, .38, .17]),
    })
    functions["base_deadline_ms"] = (
        180 + 1.6 * functions["cpu_ms_mean"] + 0.35 * functions["image_size_mb"] + 55 * functions["criticality"]
    ).round(2)

    tenants = pd.DataFrame({
        "tenant_id": [f"tenant_{i:02d}" for i in range(config.n_tenants)],
        "sensitivity": rng.choice(["low", "medium", "high"], config.n_tenants, p=[.45, .38, .17]),
        "historical_burstiness": rng.beta(2, 4, config.n_tenants),
        "security_risk": rng.beta(1.5, 8, config.n_tenants),
    })
    sensitivity_map = {"low": 0.2, "medium": 0.55, "high": 0.9}
    tenants["isolation_need"] = tenants["sensitivity"].map(sensitivity_map)

    n = config.n_requests
    time_bucket = np.sort(rng.integers(0, 240, size=n))
    coords = _client_coordinates(rng, n)
    req = pd.DataFrame({
        "request_id": [f"req_{i:05d}" for i in range(n)],
        "time_bucket": time_bucket,
        "function_id": rng.choice(functions["function_id"], n),
        "tenant_id": rng.choice(tenants["tenant_id"], n),
        "payload_kb": rng.gamma(2.2, 20, n).round(2),
        "priority": rng.choice([1, 2, 3], n, p=[.50, .33, .17]),
        "requires_gov_region": rng.choice([0, 1], n, p=[.88, .12]),
    })
    req = pd.concat([req, coords], axis=1)
    req = req.merge(functions, on="function_id", how="left").merge(tenants, on="tenant_id", how="left")

    # Workload pressure has daily-like waves and localized shocks.
    req["arrival_pressure"] = (
        0.55 + 0.25 * np.sin(req["time_bucket"] / 240 * 2 * np.pi) + rng.normal(0, 0.08, n)
    ).clip(0.05, 1.0)
    req.loc[(req["time_bucket"] > 90) & (req["time_bucket"] < 125), "arrival_pressure"] += 0.25
    req["arrival_pressure"] = req["arrival_pressure"].clip(0.05, 1.25)
    req["deadline_ms"] = (req["base_deadline_ms"] * (1.25 - 0.10 * req["priority"])).round(2)

    for region in REGIONS:
        req[f"net_ms_{region}"] = _distance_ms(req["client_lat"].values, req["client_lon"].values, region).round(2)

    regions = pd.DataFrame({
        "region": REGIONS,
        "capacity_units": [1.0, 0.95, 1.10, 0.72],
        "base_cost": [1.00, 1.08, 0.95, 1.18],
        "isolation_strength": [0.66, 0.62, 0.58, 0.86],
        "compliance_score": [0.78, 0.76, 0.73, 0.96],
    })
    return req, functions, regions


if __name__ == "__main__":
    requests, functions, regions = generate_synthetic_data()
    print(requests.head())
    print(functions.head())
    print(regions)
