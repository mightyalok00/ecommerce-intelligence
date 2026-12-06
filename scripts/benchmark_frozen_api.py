"""Local ASGI benchmark of unchanged saved forecast models."""
import asyncio
import hashlib
import json
import math
import statistics
import time
from pathlib import Path

import httpx
from api.main import app


def fingerprints():
    paths = sorted(Path("artifacts").glob("*.joblib")) + sorted(
        Path("artifacts").glob("*.keras")
    )
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


async def main():
    before = fingerprints()
    assert len(before) == 5, "Expected five published artifacts"
    results = []
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://benchmark.local"
    ) as client:
        for model in ("Last week", "Random Forest", "LSTM"):
            for weeks in (1, 8):
                async def call():
                    start = time.perf_counter()
                    response = await client.post("/predict", json={
                        "stock_code": "23166", "model": model, "weeks": weeks
                    })
                    rows = response.json().get("predictions", [])
                    valid = response.status_code == 200 and len(rows) == weeks
                    valid = valid and all(
                        math.isfinite(row["units_sold"]) and row["units_sold"] >= 0
                        for row in rows
                    )
                    return (time.perf_counter() - start) * 1000, valid

                for _ in range(3):
                    assert (await call())[1], "Warmup failed"
                for concurrency in (1, 5, 10):
                    start = time.perf_counter()
                    samples = []
                    for _ in range(30 // concurrency):
                        samples.extend(await asyncio.gather(*(
                            call() for _ in range(concurrency)
                        )))
                    elapsed = time.perf_counter() - start
                    latencies = sorted(x[0] for x in samples)
                    results.append({
                        "model": model, "weeks": weeks, "concurrency": concurrency,
                        "requests": len(samples), "successful": sum(x[1] for x in samples),
                        "p50_ms": statistics.median(latencies),
                        "p95_ms": latencies[math.ceil(.95 * len(latencies)) - 1],
                        "requests_per_second": len(samples) / elapsed,
                    })
    unchanged = before == fingerprints()
    print(json.dumps({"transport": "in-process ASGI", "results": results,
                      "artifact_hashes_unchanged": unchanged}, indent=2))
    assert unchanged and all(r["successful"] == r["requests"] for r in results)


if __name__ == "__main__":
    asyncio.run(main())
