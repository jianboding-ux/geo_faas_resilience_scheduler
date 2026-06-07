# Methodology

## Objective

The objective is to test whether a lightweight predictive scheduler can improve serverless request placement across geo-distributed regions compared with a simple nearest-compliant baseline.

The scheduling problem is intentionally narrow. For each request, the system chooses one execution region. The scheduler must balance latency, cold-start risk, tenant isolation needs, compliance-sensitive routing, and regional load.

## Synthetic data design

The generator creates:

- Function metadata: memory, CPU time, image size, statefulness, criticality, and deadline.
- Tenant metadata: sensitivity class, burstiness, security risk, and isolation need.
- Request metadata: time bucket, function ID, tenant ID, payload size, priority, client location, and compliance requirement.
- Region metadata: capacity, base cost, isolation strength, and compliance score.

The synthetic design reflects common serverless behaviors without claiming to represent any specific provider.

## Baseline method

The baseline chooses the nearest compliant region. It models a common practical heuristic: minimize network distance while satisfying a basic compliance requirement. It does not explicitly optimize cold starts, regional pressure, or isolation gap.

## Improved method

The improved method has two stages.

### Stage 1: latency prediction

A random forest regressor predicts request-region latency using request features, function characteristics, tenant risk features, region characteristics, and estimated network latency.

Random forest is used because it is lightweight, interpretable enough for feature-based analysis, and runs quickly on a laptop.

### Stage 2: scheduling score

For each incoming request, the scheduler scores every candidate region using:

- predicted latency,
- current simulated regional load,
- warm-container availability,
- tenant isolation gap,
- compliance-sensitive penalty,
- resilience penalty for overloaded regions,
- cost proxy.

The lowest-scoring region is selected.

## Evaluation metrics

The experiment reports:

- Mean latency.
- p95 latency.
- p99 latency.
- Cold-start rate.
- Deadline-miss rate.
- Isolation-violation rate.
- Mean cost proxy.

These metrics connect the scheduling decision to practical concerns in reliable serverless infrastructure.

## Reproducibility

The experiment uses a fixed random seed by default and saves request-level results, summary metrics, improvement tables, and visualizations to `results/`.
