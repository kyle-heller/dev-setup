# Inference

vLLM inference server running Mistral-7B-Instruct on a T4 GPU node.

## Deploy

```
make inference-install
```

Needs the NVIDIA device plugin installed first (`make nvidia-plugin-install`) and a GPU node pool in the cluster.

## Test

```
kubectl port-forward svc/vllm 8000:8000 -n inference

curl http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "mistralai/Mistral-7B-Instruct-v0.3", "messages": [{"role": "user", "content": "hello"}], "max_tokens": 64}'
```

## Model

Using Mistral-7B because it fits on a single T4 with room for KV cache. To swap models, change the `--model` arg in deployment.yaml and make sure it fits in GPU memory.

## HuggingFace Token

Some models need a HF token. Copy `hf-secret.yaml.example` to `hf-secret.yaml`, fill in your token, and apply it. The `.gitignore` keeps secrets out of the repo.
