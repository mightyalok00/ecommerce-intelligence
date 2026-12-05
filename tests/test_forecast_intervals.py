import unittest

import numpy as np
import pandas as pd

from training.inputs import TrainingInputError
from training.intervals import MODELS, evaluate_intervals, interval_scores, residual_radius


def fixture():
    return pd.DataFrame({
        "StockCode": [str(index) for index in range(9)] * 3,
        "week_start": pd.to_datetime(["2020-01-06"] * 9 + ["2020-01-13"] * 9 + ["2020-01-20"] * 9),
        "fold": np.repeat([1, 2, 3], 9),
        "units_sold": np.repeat([1, 5, 100], 9),
        **{model: 0.0 for model in MODELS},
    })


class ForecastIntervalTests(unittest.TestCase):
    def test_radius_uses_finite_sample_rank(self):
        self.assertEqual(residual_radius(np.arange(1, 10), 0.8), 8)
        self.assertEqual(residual_radius(np.arange(1, 10), 0.9), 9)
        with self.assertRaisesRegex(TrainingInputError, "insufficient prior errors"):
            residual_radius(np.arange(8), 0.9)

    def test_only_earlier_residuals_set_bounds_and_pooled_coverage(self):
        rows = fixture()
        intervals = evaluate_intervals(rows)
        self.assertEqual(intervals.groupby("fold")["radius"].first().to_dict(), {2: 1.0, 3: 5.0})
        self.assertTrue(intervals["lower"].eq(0).all())
        self.assertTrue(intervals["above"].all())
        self.assertTrue(intervals["calibration_end"].lt(intervals["week_start"]).all())
        summary = interval_scores(intervals, ["model", "nominal_coverage"])
        self.assertTrue(summary["test_rows"].eq(18).all())
        self.assertTrue(summary["empirical_coverage"].eq(0).all())
        self.assertTrue(summary["mean_width"].eq(3).all())

    def test_rejects_overlapping_calibration_and_test_folds(self):
        rows = fixture()
        rows.loc[rows["fold"].eq(2), "week_start"] = pd.Timestamp("2020-01-06")
        with self.assertRaisesRegex(TrainingInputError, "overlaps"):
            evaluate_intervals(rows)
