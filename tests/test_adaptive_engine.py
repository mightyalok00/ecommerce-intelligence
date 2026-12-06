import unittest

import numpy as np
import pandas as pd

from app.adaptive_engine import (
    fit_weights, fit_router, route_predictions, conformal_radius, bounds,
    promotion_gate, cluster_reliability, recommendation_gate,
    rerank_candidates, evaluate_one_week,
)


class AdaptiveTests(unittest.TestCase):
    def test_convex_weights(self):
        y = np.arange(40, dtype=float)
        x = np.column_stack([y+5, y+2, y])
        w = fit_weights(y, x)
        np.testing.assert_allclose(w, [0, 0, 1])
        self.assertAlmostEqual(w.sum(), 1)

    def test_volume_routing(self):
        y = np.ones(80)
        volume = np.arange(80)
        x = np.column_stack([np.where(volume < 40, 1, 3),
                             np.where(volume < 40, 3, 1), np.full(80, 4)])
        policy = fit_router(y, x, volume)
        np.testing.assert_allclose(route_predictions(x, volume, policy), y)

    def test_conformal(self):
        radius = conformal_radius(np.arange(10), np.zeros(10))
        self.assertEqual(radius, 9)
        lower, upper = bounds([1, 20], radius)
        np.testing.assert_allclose(lower, [0, 11])
        np.testing.assert_allclose(upper, [10, 29])
        with self.assertRaises(ValueError):
            conformal_radius([1], [0])

    def test_gate_rejects_inferior(self):
        reference = {"mae": 2, "rmse": 3}
        self.assertFalse(promotion_gate({"mae": 1, "rmse": 4}, reference, reference))
        self.assertTrue(promotion_gate({"mae": 1, "rmse": 2}, reference, reference))

    def test_cluster_flags(self):
        result = cluster_reliability([[1, 3], [5, 5.1]], [2, 2])
        self.assertEqual(result.outlier.tolist(), [False, True])
        self.assertEqual(result.ambiguous.tolist(), [False, True])

    def test_recommendation_gate(self):
        ref = {"precision": .2, "recall": .3, "ndcg": .4}
        self.assertFalse(recommendation_gate({**ref, "recall": .4, "ndcg": .3}, ref))
        self.assertTrue(recommendation_gate({**ref, "recall": .4}, ref))

    def test_rerank_excludes_seen_duplicate_unknown(self):
        pool = [{"stock_code": x} for x in ["a", "b", "b", "c", "unknown"]]
        result = rerank_candidates(pool, ["a", "b", "c"], {"a"})
        self.assertEqual({x["stock_code"] for x in result}, {"b", "c"})
        self.assertEqual(len(result), 2)

    def test_time_partition_and_hold(self):
        frame = pd.DataFrame([
            {"week_start": day, "StockCode": str(i), "units_sold": 10,
             "last_week": 12, "random_forest": 11, "lstm": 10, "volume": i}
            for day in pd.date_range("2020-01-06", periods=8, freq="7D")
            for i in range(80)
        ])
        result = evaluate_one_week(frame)
        self.assertEqual(result["rows"], [240, 160, 240])
        self.assertLess(result["selection_end"], result["calibration_end"])
        self.assertLess(result["calibration_end"], result["assessment_start"])
        self.assertEqual(result["status"], "shadow_only")
        self.assertFalse(result["metrics"]["ensemble"]["retrospective_gate"])

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            fit_weights([1], [[1, np.nan, 2]])
        with self.assertRaises(ValueError):
            cluster_reliability([[1, np.inf]], [1, 1])


if __name__ == "__main__":
    unittest.main()
