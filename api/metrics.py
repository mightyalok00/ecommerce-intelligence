from threading import Lock


class PredictionMetrics:
    """Track forecast requests for the current API process."""

    def __init__(self):
        self.lock = Lock()
        self.buckets = {}

    def record(self, version, status, duration_ms):
        with self.lock:
            bucket = self.buckets.setdefault(
                (version, status), {"requests": 0, "total_ms": 0.0, "max_ms": 0.0}
            )
            bucket["requests"] += 1
            bucket["total_ms"] += duration_ms
            bucket["max_ms"] = max(bucket["max_ms"], duration_ms)

    def snapshot(self):
        with self.lock:
            requests = sum(bucket["requests"] for bucket in self.buckets.values())
            errors = sum(bucket["requests"] for (_, status), bucket in self.buckets.items() if status >= 400)
            breakdown = [
                {
                    "model_version": version, "status": status, "requests": bucket["requests"],
                    "mean_latency_ms": round(bucket["total_ms"] / bucket["requests"], 2),
                    "max_latency_ms": round(bucket["max_ms"], 2),
                }
                for (version, status), bucket in sorted(self.buckets.items())
            ]
        return {
            "requests": requests, "errors": errors,
            "error_rate": errors / requests if requests else 0.0,
            "by_model_and_status": breakdown,
        }
