"""Run the reproducible FaaS scheduling experiment.

Usage:
    python experiments/run_experiment.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from src.baseline import simulate_baseline
from src.data_generator import GeneratorConfig, generate_synthetic_data
from src.evaluation import improvement_table, summarize_results
from src.model import simulate_predictive_scheduler, train_latency_predictor
from src.preprocessing import create_training_table, train_test_tables
from src.visualization import plot_metric_comparison, plot_region_distribution


def main() -> None:
    output_dir = ROOT / "results"
    output_dir.mkdir(exist_ok=True)

    requests, functions, regions = generate_synthetic_data(GeneratorConfig(n_requests=2500, seed=42))
    candidate_table = create_training_table(requests, regions)
    train_table, test_table = train_test_tables(candidate_table, test_size=0.25, seed=42)
    predictor = train_latency_predictor(train_table, test_table)

    # Evaluate scheduling on a held-out request set to avoid reporting on all
    # requests used to fit the latency predictor.
    heldout_ids = test_table["request_id"].drop_duplicates()
    eval_requests = requests[requests["request_id"].isin(heldout_ids)].copy()

    baseline_results = simulate_baseline(eval_requests, regions)
    improved_results = simulate_predictive_scheduler(eval_requests, regions, predictor)
    all_results = pd.concat([baseline_results, improved_results], ignore_index=True)

    summary = summarize_results(all_results)
    improvements = improvement_table(summary)

    all_results.to_csv(output_dir / "request_level_results.csv", index=False)
    summary.to_csv(output_dir / "summary_metrics.csv", index=False)
    improvements.to_csv(output_dir / "improvement_over_baseline.csv", index=False)
    chart1 = plot_metric_comparison(summary, output_dir)
    chart2 = plot_region_distribution(all_results, output_dir)

    print("Latency predictor holdout MAE (ms):", round(predictor.mae_ms, 2))
    print("\nSummary metrics:")
    print(summary.to_string(index=False))
    print("\nImprovement over baseline:")
    print(improvements.to_string(index=False))
    print(f"\nSaved outputs to: {output_dir}")
    print(f"Charts: {chart1.name}, {chart2.name}")


if __name__ == "__main__":
    main()
