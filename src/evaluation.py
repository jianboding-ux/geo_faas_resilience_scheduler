"""Evaluation metrics for scheduling experiments."""

from __future__ import annotations

import pandas as pd


def summarize_results(results: pd.DataFrame) -> pd.DataFrame:
    """Aggregate latency, reliability, isolation, and cost metrics by method."""
    summary = results.groupby("method").agg(
        requests=("request_id", "count"),
        mean_latency_ms=("latency_ms", "mean"),
        p95_latency_ms=("latency_ms", lambda x: x.quantile(0.95)),
        p99_latency_ms=("latency_ms", lambda x: x.quantile(0.99)),
        cold_start_rate=("cold_start", "mean"),
        deadline_miss_rate=("deadline_miss", "mean"),
        isolation_violation_rate=("isolation_violation", "mean"),
        mean_cost_proxy=("cost_proxy", "mean"),
    ).reset_index()
    numeric_cols = [c for c in summary.columns if c != "method"]
    summary[numeric_cols] = summary[numeric_cols].round(4)
    return summary


def improvement_table(summary: pd.DataFrame, baseline_name: str = "nearest_compliant_baseline") -> pd.DataFrame:
    """Calculate percentage improvements compared with the baseline."""
    baseline = summary[summary["method"] == baseline_name].iloc[0]
    rows = []
    lower_is_better = [
        "mean_latency_ms", "p95_latency_ms", "p99_latency_ms", "cold_start_rate",
        "deadline_miss_rate", "isolation_violation_rate", "mean_cost_proxy",
    ]
    for _, row in summary.iterrows():
        if row["method"] == baseline_name:
            continue
        out = {"method": row["method"]}
        for col in lower_is_better:
            out[f"{col}_improvement_pct"] = round((baseline[col] - row[col]) / max(baseline[col], 1e-9) * 100, 2)
        rows.append(out)
    return pd.DataFrame(rows)
