"""Evaluate aligned weekly forecasts without loading training dependencies."""
import math
from datetime import date
from collections import defaultdict
from statistics import fmean

MODELS = ("last_week", "random_forest", "lstm")


def evaluate(records):
    weeks = defaultdict(list)
    seen = set()
    for row in records:
        week = str(row["week_start"])[:10]
        product = str(row["StockCode"]).strip()
        key = week, product
        if date.fromisoformat(week).weekday() or not product or key in seen:
            raise ValueError(f"Invalid or duplicate product-week {key}")
        seen.add(key)
        values = [float(row[field]) for field in ("units_sold", *MODELS)]
        if not all(map(math.isfinite, values)):
            raise ValueError(f"Non-finite value at {key}")
        weeks[week].append([v - values[0] for v in values[1:]])
    if not seen:
        raise ValueError("No labelled forecasts")

    def scores(rows):
        result = {}
        for model, errors in zip(MODELS, zip(*rows)):
            result[model] = dict(mae=fmean(map(abs, errors)), bias=fmean(errors),
                                 rmse=math.sqrt(fmean(e * e for e in errors)))
        return result

    weekly = {}
    for week, rows in sorted(weeks.items()):
        metrics = scores(rows)
        weekly[week] = dict(count=len(rows), metrics=metrics,
                            review=metrics["lstm"]["mae"] > metrics["last_week"]["mae"])
    return dict(count=len(seen), weekly=weekly,
                overall=scores([r for group in weeks.values() for r in group]))


def psi(ref, current, field):
    """Population stability index in fixed demand bands, with half-count smoothing."""
    import bisect
    def shares(rows):
        counts = [0.5] * 7
        for r in rows:
            counts[bisect.bisect_left([0, 1, 5, 20, 50, 100], float(r[field]))] += 1
        return [v / sum(counts) for v in counts]
    return sum((a - b) * math.log(a / b) for a, b in zip(shares(ref), shares(current)))


def monitor(rows, ref):
    score = evaluate(rows)
    for week, item in score["weekly"].items():
        sample = [r for r in rows if r["week_start"] == week]
        item["psi"] = {col: psi(ref, sample, col) for col in ("last_week", "lstm")}
        item["drift"] = max(item["psi"].values()) >= 0.2
    return score
