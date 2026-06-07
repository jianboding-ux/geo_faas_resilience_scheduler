"""Visualization helpers for FaaS scheduling results."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def plot_metric_comparison(summary: pd.DataFrame, output_dir: str | Path) -> Path:
    """Save a compact comparison chart for key metrics."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    metrics = ["p95_latency_ms", "deadline_miss_rate", "isolation_violation_rate", "cold_start_rate"]
    normalized = summary.set_index("method")[metrics].copy()
    for col in metrics:
        normalized[col] = normalized[col] / max(normalized[col].max(), 1e-9)
    ax = normalized.plot(kind="bar", figsize=(10, 5))
    ax.set_title("Normalized Scheduler Metric Comparison")
    ax.set_ylabel("Normalized value, lower is better")
    ax.set_xlabel("Scheduling method")
    ax.legend(loc="best")
    plt.tight_layout()
    path = output / "metric_comparison.png"
    plt.savefig(path, dpi=160)
    plt.close()
    return path


def plot_region_distribution(results: pd.DataFrame, output_dir: str | Path) -> Path:
    """Save a chart showing how each method distributes traffic by region."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    dist = pd.crosstab(results["method"], results["assigned_region"], normalize="index")
    ax = dist.plot(kind="bar", stacked=True, figsize=(10, 5))
    ax.set_title("Assigned Region Distribution by Scheduling Method")
    ax.set_ylabel("Share of requests")
    ax.set_xlabel("Scheduling method")
    plt.tight_layout()
    path = output / "region_distribution.png"
    plt.savefig(path, dpi=160)
    plt.close()
    return path
