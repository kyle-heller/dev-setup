#!/usr/bin/env python3
"""Load test for vLLM inference endpoint."""

import argparse
import asyncio
import time
import statistics

import aiohttp


DEFAULT_PROMPT = "Explain Kubernetes pod scheduling in two sentences."


async def send_request(session, url, prompt, model):
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 128,
        "stream": True,
    }

    start = time.time()
    ttft = None
    try:
        async with session.post(
            f"{url}/v1/chat/completions",
            json=payload,
            timeout=aiohttp.ClientTimeout(total=120),
        ) as resp:
            async for line in resp.content:
                decoded = line.decode("utf-8").strip()
                if decoded.startswith("data: ") and decoded != "data: [DONE]":
                    if ttft is None:
                        ttft = time.time() - start
            latency = time.time() - start
            return {"latency": latency, "ttft": ttft, "status": resp.status, "error": None}
    except Exception as e:
        latency = time.time() - start
        return {"latency": latency, "ttft": ttft, "status": 0, "error": str(e)}


async def run_load_test(url, concurrency, total_requests, prompt, model):
    semaphore = asyncio.Semaphore(concurrency)
    results = []

    async def bounded_request():
        async with semaphore:
            result = await send_request(session, url, prompt, model)
            results.append(result)

    print(f"Target:      {url}")
    print(f"Concurrency: {concurrency}")
    print(f"Requests:    {total_requests}")
    print()

    connector = aiohttp.TCPConnector(limit=concurrency)
    async with aiohttp.ClientSession(connector=connector) as session:
        start = time.time()
        await asyncio.gather(*[bounded_request() for _ in range(total_requests)])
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

    ttfts = sorted([r["ttft"] for r in results if r["ttft"] is not None])
    if ttfts:
        print()
        print(f"TTFT p50:    {ttfts[len(ttfts) // 2]:.3f}s")
        print(f"TTFT p95:    {ttfts[int(len(ttfts) * 0.95)]:.3f}s")
        print(f"TTFT p99:    {ttfts[int(len(ttfts) * 0.99)]:.3f}s")

    print(f"\nErrors:      {len(errors)}/{total_requests}")
    if errors:
        for e in errors[:5]:
            print(f"  {e['error']}")


def main():
    parser = argparse.ArgumentParser(description="vLLM inference load test")
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--prompt", default=DEFAULT_PROMPT)
    parser.add_argument("--model", default="mistralai/Mistral-7B-Instruct-v0.3")
    args = parser.parse_args()

    asyncio.run(run_load_test(args.url, args.concurrency, args.requests, args.prompt, args.model))


if __name__ == "__main__":
    main()
