#!/usr/bin/env python3
"""Load test for vLLM inference endpoint."""

import argparse
import time
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests


DEFAULT_PROMPT = "Explain Kubernetes pod scheduling in two sentences."


def send_request(url, prompt, model):
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 128,
    }

    start = time.time()
    try:
        resp = requests.post(f"{url}/v1/chat/completions", json=payload, timeout=120)
        latency = time.time() - start
        return {"latency": latency, "status": resp.status_code, "error": None}
    except Exception as e:
        latency = time.time() - start
        return {"latency": latency, "status": 0, "error": str(e)}


def main():
    parser = argparse.ArgumentParser(description="vLLM inference load test")
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--prompt", default=DEFAULT_PROMPT)
    parser.add_argument("--model", default="mistralai/Mistral-7B-Instruct-v0.3")
    args = parser.parse_args()

    print(f"Target:      {args.url}")
    print(f"Concurrency: {args.concurrency}")
    print(f"Requests:    {args.requests}")
    print()

    results = []
    start = time.time()

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [
            pool.submit(send_request, args.url, args.prompt, args.model)
            for _ in range(args.requests)
        ]
        for f in as_completed(futures):
            results.append(f.result())

    total_time = time.time() - start

    latencies = sorted([r["latency"] for r in results if r["error"] is None])
    errors = [r for r in results if r["error"] is not None]

    if latencies:
        print(f"Total time:  {total_time:.2f}s")
        print(f"Requests/s:  {len(latencies) / total_time:.2f}")
        print(f"Mean:        {statistics.mean(latencies):.3f}s")
        print(f"p50:         {latencies[len(latencies) // 2]:.3f}s")
        print(f"p95:         {latencies[int(len(latencies) * 0.95)]:.3f}s")
        print(f"p99:         {latencies[int(len(latencies) * 0.99)]:.3f}s")

    print(f"Errors:      {len(errors)}/{args.requests}")
    if errors:
        for e in errors[:5]:
            print(f"  {e['error']}")


if __name__ == "__main__":
    main()
