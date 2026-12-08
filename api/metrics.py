from threading import Lock


class PredictionMetrics:
    """Track forecast requests for the current API process."""

    def __init__(self):
        self.lock = Lock()
        self.buckets = {}

    def record(self, version, status, duration_ms):
        with self.lock:
            bucket = self.buckets.setdefault(
                (version, status), {"requests": 0, "total_ms": 0.0, "max_ms": 0.0,
                                    "latency_buckets": [0] * 6}
            )
            bucket["requests"] += 1
            bucket["total_ms"] += duration_ms
            bucket["max_ms"] = max(bucket["max_ms"], duration_ms)
            for index, limit in enumerate((10, 50, 100, 250, 500, 1000)):
                if duration_ms <= limit:
                    bucket["latency_buckets"][index] += 1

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

    def prometheus(self):
        """Return process-local counters and cumulative latency histograms."""
        lines = ["# TYPE retail_forecast_requests_total counter",
                 "# TYPE retail_forecast_latency_seconds histogram"]
        with self.lock:
            for (version, status), bucket in sorted(self.buckets.items()):
                safe_version = str(version).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
                labels = f'model_version="{safe_version}",status="{status}"'
                lines.append(f'retail_forecast_requests_total{{{labels}}} {bucket["requests"]}')
                for limit, count in zip(("0.01", "0.05", "0.1", "0.25", "0.5", "1"), bucket["latency_buckets"]):
                    lines.append(f'retail_forecast_latency_seconds_bucket{{{labels},le="{limit}"}} {count}')
                lines.append(f'retail_forecast_latency_seconds_bucket{{{labels},le="+Inf"}} {bucket["requests"]}')
                lines.append(f'retail_forecast_latency_seconds_count{{{labels}}} {bucket["requests"]}')
                lines.append(f'retail_forecast_latency_seconds_sum{{{labels}}} {bucket["total_ms"] / 1000}')
        return "\n".join(lines) + "\n"
