# Inference Platform Architecture

How the GPU inference layer fits into the platform.

## Overview

```
Client → Gateway API (HTTPRoute /v1/*) → vLLM Service → vLLM Pod [GPU node, T4]
                                                              |
                                                Prometheus ← /metrics
                                                              |
                                                          Grafana
```

## GPU Node Pool

Separate AKS node pool running `Standard_NC4as_T4_v3` (1x NVIDIA T4, 4 vCPU, 28 GiB). Tainted with `nvidia.com/gpu=present:NoSchedule` so nothing else lands there. Scale-to-zero in prod — AKS cluster autoscaler removes the node when no GPU pods are pending.

Dev uses spot instances (~$0.11/hr vs $0.38/hr on-demand). Prod is on-demand because getting preempted mid-inference is bad.

NVIDIA device plugin runs as a privileged DaemonSet on GPU nodes only (nodeSelector on `nvidia.com/gpu.present=true`). This is the bit that requires PSS exemptions.

## vLLM

Running Mistral-7B-Instruct-v0.3. Chose it because it fits on a single T4 with room for KV cache. vLLM handles memory management with PagedAttention so you don't have to worry about pre-allocating GPU memory for different sequence lengths.

Key args:
- `--max-model-len 4096` — keeps memory usage predictable
- `--gpu-memory-utilization 0.90` — leaves 10% headroom
- `--enable-prefix-caching` — helps when lots of requests share system prompts

The `/dev/shm` volume mount is important — vLLM uses shared memory for tensor operations between processes. Without it everything still works but throughput drops.

## Security

- PSS exemptions for `nvidia-device-plugin` and `inference` namespaces (device plugin is privileged, can't avoid it)
- Gatekeeper exclusions for the same namespaces plus `monitoring`
- `vllm/` and `nvcr.io/nvidia/` added to allowed image repos
- Network policies: default-deny with allows for DNS, gateway ingress (port 8000), prometheus scrape (port 8000), external HTTPS (model downloads), and same-namespace traffic

## Monitoring

kube-prometheus-stack with a ServiceMonitor that scrapes vLLM's `/metrics` endpoint every 15s. Grafana dashboard in a ConfigMap (auto-provisioned by the sidecar).

Metrics that matter:
- TTFT (time to first token) is the latency users actually feel, p95 should stay under 500ms
- Tokens/s for throughput — Mistral-7B on T4 does roughly 30-40 tok/s per request
- Keep an eye on KV cache usage, once it's above 95% you're about to start queuing
- Queue depth — if waiting requests grow faster than they drain you need another node

## Cost

| | Dev | Prod |
|---|---|---|
| GPU node | Spot T4 ~$80/mo | On-demand T4 ~$275/mo |
| Scale-to-zero | yes | yes |
| Actual cost (8hr/day) | ~$27/mo | ~$92/mo |

These are rough estimates. Actual depends on usage patterns and spot pricing.
