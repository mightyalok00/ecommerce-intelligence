from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import pandas as pd

from training import diagnostics
from training.inputs import TrainingInputError


class ForecastDiagnosticTests(unittest.TestCase):
    def test_history_cohorts_are_causal_and_score_identical_rows(self):
        weeks = pd.date_range("2020-01-06", periods=5, freq="W-MON")
        weekly = pd.DataFrame({
            "StockCode": ["A"] * 5 + ["B"] * 5 + ["C"] * 5,
            "week_start": weeks.tolist() * 3,
            "units_sold": [0, 0, 0, 0, 30, 5, 0, 10, 0, 0, 3, 3, 3, 3, 2],
        })
        predictions = weekly.loc[weekly["week_start"].eq(weeks[-1])].assign(
            fold=1, moving_average_4w=[0, 3.75, 3], last_week=[0, 0, 3],
            random_forest=[10, 0, 4], lstm=[8, 0, 5], seasonal_naive=[np.nan, 6, 2],
        )
        cohorts = diagnostics.classify_history(weekly, predictions).set_index("StockCode")
        self.assertEqual(cohorts["zero_sales_frequency"].to_dict(),
                         {"A": "always", "B": "sometimes", "C": "never"})
        self.assertEqual(cohorts["sales_volume"].to_dict(), {"A": "lower", "B": "higher", "C": "lower"})

        scores = diagnostics.one_week_scores(cohorts, diagnostics.ONE_WEEK_MODELS)
        all_rows = scores.query("scope == 'all_test_rows' and dimension == 'overall'")
        overlap = scores.query("scope == 'seasonal_overlap' and dimension == 'overall'")
        self.assertEqual(all_rows["test_rows"].tolist(), [3] * 4)
        self.assertEqual(overlap["test_rows"].tolist(), [2] * 5)
        self.assertEqual(overlap.loc[overlap["model"].eq("seasonal_naive"), "mae"].item(), 3)

    def test_tuned_predictions_must_match_folds_and_actuals(self):
        rows = pd.DataFrame({
            "StockCode": ["A"], "week_start": [pd.Timestamp("2020-01-06")],
            "fold": [1], "units_sold": [3],
        })
        tuned = rows.assign(tuned_random_forest=4)
        self.assertEqual(diagnostics.attach_tuned(rows, tuned)["tuned_random_forest"].item(), 4)
        with self.assertRaisesRegex(TrainingInputError, "identical fold keys and actuals"):
            diagnostics.attach_tuned(rows, tuned.assign(fold=2))

    def test_horizons_exclude_one_week_and_require_paired_cohorts(self):
        report = Path(__file__).resolve().parents[1] / "reports/forecast_horizon_metrics.csv"
        horizons = diagnostics.read_horizons(report)
        self.assertEqual(set(horizons["horizon"]), set(range(2, 9)))
        self.assertEqual(len(horizons), 63)
        self.assertTrue(horizons.groupby(["horizon", "volume_group"])["is_lowest_mae"].any().all())
        with TemporaryDirectory() as directory:
            invalid = Path(directory) / "horizons.csv"
            horizons = horizons.drop(columns="is_lowest_mae")
            horizons.loc[horizons.index[0], "samples"] += 1
            horizons.to_csv(invalid, index=False)
            with self.assertRaisesRegex(TrainingInputError, "common positive row counts"):
                diagnostics.read_horizons(invalid)
