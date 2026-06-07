# Limitations

This repository is a focused research prototype. Its limitations are intentional and should be considered when interpreting results.

## Synthetic workload

The workload is synthetic. It is designed to encode plausible relationships among cold starts, image size, tenant sensitivity, client geography, regional capacity, and load pressure. It is not a substitute for real provider traces.

## Simplified scheduling model

The scheduler assigns each request to one region. It does not include real container provisioning, autoscaler control loops, VM placement, queue admission control, or provider-specific APIs.

## Simplified isolation representation

Tenant isolation is represented as a scalar gap between workload need and regional isolation strength. Real-world isolation involves hardware, kernel, runtime, networking, identity, monitoring, and policy controls.

## Compliance abstraction

The compliance score and government-region simulation are abstractions for research experimentation. They should not be interpreted as legal or regulatory guidance.

## Cost proxy

The cost metric is a proxy based on memory and execution latency. It is not a cloud billing model.

## Future work

Potential extensions include:

- Integration with public serverless traces.
- Online learning for changing workload conditions.
- Explicit queueing models.
- Adversarial burst simulation.
- Region failure and disaster-recovery scenarios.
- Policy constraints for critical public-sector workloads.
- Feature attribution for scheduler decisions.
