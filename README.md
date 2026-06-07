# Geo-FaaS Resilience Scheduler

## Project overview

`geo_faas_resilience_scheduler` is a Python research prototype for evaluating how geo-distributed Function-as-a-Service platforms can reduce cold-start latency while also considering multi-tenant resource isolation, compliance-sensitive routing, and regional load stress.

The repository is intentionally focused on one technical problem: **risk-aware scheduling for serverless function invocations across multiple U.S. regions under cold-start and resource-interference constraints**.

This is a research prototype, not a production cloud scheduler.

## Research problem

Serverless platforms are increasingly used for public services, emergency data pipelines, financial systems, health-adjacent analytics, and other latency-sensitive digital infrastructure. In a multi-tenant FaaS platform, a request may experience high latency because the selected region lacks a warm container, is under regional pressure, or has insufficient isolation strength for sensitive workloads.

The research question is:

> Can a lightweight predictive scheduler reduce p95 latency, deadline misses, cold-start frequency, and isolation-risk events compared with a nearest-compliant routing baseline?

## Why the topic matters

Reliable cloud infrastructure is nationally important because many public and private digital services depend on low-latency, resilient, and secure serverless execution. Cold starts can delay urgent workloads, while poor tenant isolation can increase operational risk during traffic surges. This project studies these issues in a reproducible, laptop-friendly setting.

## Repository structure

```text
geo_faas_resilience_scheduler/
  README.md
  requirements.txt
  LICENSE
  .gitignore
  src/
    data_generator.py
    preprocessing.py
    baseline.py
    model.py
    evaluation.py
    visualization.py
  experiments/
    run_experiment.py
  docs/
    methodology.md
    limitations.md
    research_positioning.md
  tests/
    test_basic.py
```

## Installation

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Quick start

Run the full experiment:

```bash
python experiments/run_experiment.py
```

Run tests:

```bash
pytest
```

## Methodology summary

The experiment generates a synthetic workload with function metadata, tenant sensitivity profiles, geo-distributed region characteristics, request deadlines, network latency estimates, and bursty arrival pressure. It compares two scheduling methods:

1. **Nearest-compliant baseline**: chooses the geographically closest region that satisfies a minimal compliance rule.
2. **Predictive isolation-aware scheduler**: trains a lightweight random forest latency predictor and uses a scoring function that combines predicted latency, warm-container availability, regional load, isolation gap, compliance risk, resilience penalty, and cost proxy.

Evaluation metrics include mean latency, p95 latency, p99 latency, cold-start rate, deadline-miss rate, isolation-violation rate, and mean cost proxy.

## Example output

After running the experiment, the script prints tables similar to:

```text
Latency predictor holdout MAE (ms): 8.34

Summary metrics:
                     method  requests  mean_latency_ms  p95_latency_ms  p99_latency_ms  cold_start_rate  deadline_miss_rate  isolation_violation_rate  mean_cost_proxy
 nearest_compliant_baseline      1500         ...            ...            ...              ...              ...                    ...                 ...
predictive_isolation_scheduler   1500         ...            ...            ...              ...              ...                    ...                 ...
```

The exact values may differ slightly by Python and library version.

Generated files are saved under `results/`:

```text
results/request_level_results.csv
results/summary_metrics.csv
results/improvement_over_baseline.csv
results/metric_comparison.png
results/region_distribution.png
```

## Limitations

This project uses synthetic data rather than real cloud provider traces. The scheduler is designed for research evaluation and does not implement production features such as container orchestration, real-time autoscaling APIs, service-level objective contracts, or secure workload attestation. See `docs/limitations.md` for details.

## Future work

Future extensions could include public trace integration, online learning, queueing-theoretic modeling, adversarial load injection, richer region failure simulation, and a dashboard for scenario analysis.

## Disclaimer

This repository is a research prototype. It is intended to demonstrate a reproducible technical approach to a specific cloud infrastructure research problem and should not be interpreted as a production-ready cloud platform component.
