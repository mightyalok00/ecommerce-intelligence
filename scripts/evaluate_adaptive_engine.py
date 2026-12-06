"""Evaluate frozen inference candidates without retraining or promoting them."""
import json
from app.adaptive_serving import historical_policy, recommendation_audit, segment_snapshot


def main():
    policy = historical_policy()
    segments = segment_snapshot()
    result = {"forecast": policy, "recommendation": recommendation_audit(),
              "segmentation": {"customers": len(segments),
                               "outliers": int(segments.outlier.sum()),
                               "ambiguous": int(segments.ambiguous.sum())},
              "production_promotion": False}
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
