# Research Positioning

## Relationship to the person's research and professional field

This project is positioned at the intersection of serverless cloud computing, cold-start latency optimization, multi-tenant resource isolation, and geo-distributed systems. Those themes align closely with work on Function-as-a-Service performance, practical consensus and distributed data systems, and resource isolation in multi-tenant cloud platforms.

The prototype translates those research themes into a concrete implementation: a reproducible scheduler that evaluates how cold-start behavior, regional load, compliance-sensitive routing, and tenant isolation requirements interact in a geo-distributed FaaS environment.

## Practical relevance of the problem

Serverless platforms support many services where latency, reliability, and isolation matter. Examples include public information systems, emergency-response data pipelines, cybersecurity analytics, financial data processing, and other digital infrastructure workloads. A scheduling method that reduces cold starts and deadline misses while limiting isolation-risk events can contribute to more dependable cloud operations.

The project is also relevant to resilient U.S. digital infrastructure because it focuses on realistic operational concerns: regional stress, bursty demand, tenant interference, compliance-sensitive placement, and measurable service-level outcomes.

## Technical implementation ability demonstrated

The repository demonstrates the ability to:

- Formalize a cloud systems research question as an executable experiment.
- Design synthetic data that captures workload, tenant, function, and region-level factors.
- Implement a baseline method and a more advanced predictive scheduler.
- Train and evaluate a lightweight machine-learning model without relying on heavy frameworks.
- Define practical metrics for latency, reliability, isolation risk, and cost.
- Produce reproducible outputs, tests, documentation, and visualizations.

## Real-world impact

Although this is not a production scheduler, it provides a compact experimental framework for studying how serverless infrastructure can be made more reliable and safer under multi-tenant and geo-distributed conditions. The approach can support future research on latency-sensitive public services, secure cloud infrastructure, and resilient distributed systems.
