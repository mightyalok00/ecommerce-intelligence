"""Offline factual contract checks, not an independent QA accuracy benchmark."""
import json
import math
from unittest.mock import patch

from app.retailgpt import respond

CASES = [
    ("Compare model MAE", "lstm_test_metrics.csv", "26.02 MAE", 3),
    ("Compare model RMSE", "lstm_test_metrics.csv", "95.85 RMSE", 3),
    ("Random Forest model performance", "lstm_test_metrics.csv", "28.95 MAE", 3),
    ("Monthly net sales", "mysql_monthly_net_sales.csv", "not profit", 13),
    ("Customer segments", "customer_segment_profiles.csv", "historical behavior", 3),
    ("Popular products", "popular_products.csv", "not personalized", 10),
    ("Top products by revenue", "popular_products.csv", "unavailable", 10),
    ("Predict 23166 for 9 weeks", "Forecast input validation", "1 to 8 weeks", 0),
]


def main():
    results = []
    with patch("app.retailgpt.mcp_rows", return_value=None):
        for question, source, phrase, count in CASES:
            reply = respond(question, use_llm=False)
            finite = all(
                math.isfinite(value) for row in reply.rows
                for value in row.values() if isinstance(value, float)
            )
            passed = (reply.source == source and phrase in reply.answer
                      and len(reply.rows) == count and finite)
            results.append({"question": question, "passed": passed,
                            "source": reply.source, "rows": len(reply.rows)})
    report = {"scope": "author-written deterministic offline factual contracts",
              "passed": sum(row["passed"] for row in results),
              "total": len(results), "cases": results}
    print(json.dumps(report, indent=2))
    if report["passed"] != report["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
