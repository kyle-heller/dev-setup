# ADR-013: GPU Inference Platform Layer

**Status:** Accepted
**Date:** 2026-03-29

Getting asked to host ML inference workloads. No GPU support in the cluster right now — no node pools, no device plugins, no scheduling story. Teams would have to figure it out themselves.

I picked vLLM over Triton because it's simpler for LLM workloads — PagedAttention for memory efficiency, OpenAI-compatible API out of the box, decent Prometheus metrics. Triton is more flexible but I don't need that generality yet.

GPU nodes get a taint (`nvidia.com/gpu=present:NoSchedule`) so non-GPU pods never land there. Scale-to-zero in prod keeps costs down — AKS autoscaler removes GPU nodes when nothing needs them. Spot instances in dev, on-demand in prod.

NVIDIA device plugin needs privileged access (no way around it), so PSS exemptions and Gatekeeper exclusions scoped to just the `nvidia-device-plugin` and `inference` namespaces. Network policies follow the same default-deny pattern as team namespaces.

Monitoring with kube-prometheus-stack — went with that over Azure Monitor because I want the Grafana dashboards and custom ServiceMonitors. The metrics I care about: time-to-first-token, tokens/second, KV cache utilization, queue depth.

Cost: T4 spot in East US 2 is ~$0.11/hr. Scale-to-zero means you only pay when inference is active.
