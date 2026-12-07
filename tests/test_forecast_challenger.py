import unittest

import numpy as np
import pandas as pd

from training.forecast_challenger import candidate_features, evaluate_fold
from training.demand_features import weekly_features


def sample():
    weeks = pd.date_range("2024-01-01", periods=32, freq="7D")
    return pd.DataFrame([
        {"StockCode": code, "week_start": week, "units_sold": float(10 + i % 5)}
        for code in ("A", "B") for i, week in enumerate(weeks)
    ])


class ForecastChallengerTests(unittest.TestCase):
    def test_target_changes_do_not_change_current_features(self):
        frame = sample()
        original = candidate_features(frame)
        frame.loc[20, "units_sold"] = 99999
        changed = candidate_features(frame)
        pd.testing.assert_series_equal(
            original.loc[20].drop("units_sold"),
            changed.loc[20].drop("units_sold"),
        )

    def test_gap_and_product_boundary(self):
        frame = sample().drop(index=5)
        features = candidate_features(frame)
        self.assertTrue(np.isnan(features.loc[6, "history_1"]))
        self.assertTrue(np.isnan(features.loc[32, "history_1"]))
        self.assertTrue(np.isnan(features.loc[7, "mean_4"]))

    def test_training_and_common_test_rows(self):
        prefix = weekly_features(sample(), require_contiguous_history=True)
        estimates, trials, selected = evaluate_fold(prefix)
        self.assertEqual(len(estimates), 16)
        self.assertEqual(len(trials), 16)
        self.assertTrue(np.isfinite(estimates["candidate"]).all())
        self.assertFalse(estimates.duplicated(["StockCode", "week_start"]).any())
        self.assertTrue(0 <= selected["weight"] <= 1)


if __name__ == "__main__":
    unittest.main()
