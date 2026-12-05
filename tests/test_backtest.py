from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from training import backtest, cli


def weekly_fixture():
    weeks = pd.date_range("2020-01-06", periods=44, freq="W-MON")
    return pd.DataFrame({
        "StockCode": "00123",
        "week_start": weeks,
        "units_sold": np.arange(len(weeks), dtype=float),
    })


class BacktestTests(unittest.TestCase):
    def test_cutoffs_leave_non_overlapping_eight_week_test_windows(self):
        weeks = pd.DatetimeIndex(weekly_fixture()["week_start"])
        self.assertEqual(backtest.rolling_cutoffs(weeks, 3).tolist(), weeks[[27, 35, 43]].tolist())
        with self.assertRaisesRegex(ValueError, "at least 37 weeks"):
            backtest.rolling_cutoffs(weeks[:36], 3)
        with self.assertRaisesRegex(ValueError, "consecutive calendar weeks"):
            backtest.rolling_cutoffs(weeks.delete(2), 3)

    def test_lags_use_only_preceding_sales_and_exclude_gaps(self):
        weekly = weekly_fixture().drop(index=4).assign(lag_1=9999)
        features = backtest.build_features(weekly.sample(frac=1, random_state=42))
        self.assertTrue(pd.isna(features.loc[8, "lag_1"]))
        self.assertEqual(features.loc[9, "lag_1"], 8)
        self.assertEqual(features.loc[9, "lag_4"], 5)
        self.assertEqual(features.loc[9, "previous_4_mean"], 6.5)

    def test_fold_models_fit_on_earlier_weeks_and_score_the_same_rows(self):
        weekly = backtest.build_features(weekly_fixture())
        prefix = weekly.iloc[:28]
        train_weeks = prefix["week_start"].iloc[4:12].tolist()
        validation_weeks = prefix["week_start"].iloc[12:20].tolist()
        test_weeks = prefix["week_start"].iloc[20:28].tolist()

        def fit_lstm(train, validation):
            self.assertEqual(train["week_start"].tolist(), train_weeks)
            self.assertEqual(validation["week_start"].tolist(), validation_weeks)
            return object(), object(), pd.DataFrame({"val_loss": [1.0]})

        def score_lstm(_model, _scaler, test, comparison):
            self.assertEqual(test["week_start"].tolist(), test_weeks)
            self.assertEqual(comparison["week_start"].tolist(), test_weeks)
            scored = comparison.assign(lstm=comparison["units_sold"] + 2)
            return scored, backtest.summarize(scored).set_index("model")

        with patch("training.backtest.lstm.fit_lstm", side_effect=fit_lstm):
            with patch("training.backtest.lstm.score_lstm", side_effect=score_lstm):
                predictions, metrics, window = backtest.evaluate_fold(prefix)
        self.assertEqual(predictions["week_start"].tolist(), test_weeks)
        self.assertEqual(set(metrics["model"]), set(backtest.MODELS))
        self.assertEqual(window["test_rows"], 8)
        self.assertEqual(window["train_end"], train_weeks[-1].date().isoformat())

    def test_backtest_publishes_disjoint_fold_predictions_and_pooled_metrics(self):
        weekly = weekly_fixture()
        prefixes = []

        def evaluate(prefix):
            prefixes.append(len(prefix))
            predictions = prefix.tail(8)[["StockCode", "week_start", "units_sold"]].copy()
            actual = predictions["units_sold"]
            predictions = predictions.assign(last_week=actual - 1, random_forest=actual, lstm=actual + 2)
            return predictions, backtest.summarize(predictions), {"test_rows": len(predictions)}

        with TemporaryDirectory() as directory:
            source = Path(directory) / "weeks.csv"
            output = Path(directory) / "backtest"
            weekly.to_csv(source, index=False)
            with patch("training.backtest.evaluate_fold", side_effect=evaluate):
                cli.main(["backtest", "--input", str(source), "--output-dir", str(output)])

            predictions = pd.read_csv(output / "backtest_predictions.csv", dtype={"StockCode": str})
            summary = pd.read_csv(output / "backtest_summary.csv").set_index("model")
            self.assertEqual(prefixes, [28, 36, 44])
            self.assertEqual(predictions.groupby("fold").size().tolist(), [8, 8, 8])
            self.assertFalse(predictions.duplicated(["StockCode", "week_start"]).any())
            self.assertEqual(summary["mae"].to_dict(), {"last_week": 1, "random_forest": 0, "lstm": 2})
            self.assertEqual(summary["test_rows"].tolist(), [24, 24, 24])
            self.assertTrue((output / "run_manifest.json").is_file())
