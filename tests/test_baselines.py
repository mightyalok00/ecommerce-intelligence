import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import pandas as pd

from training import baselines, cli
from training.manifest import sha256


def comparison_fixture():
    weeks = pd.date_range("2020-01-06", periods=20, freq="W-MON")
    weekly = pd.concat([
        pd.DataFrame({"StockCode": "00123", "week_start": weeks,
                      "units_sold": np.arange(20)}),
        pd.DataFrame({"StockCode": "00456", "week_start": weeks[1:],
                      "units_sold": np.arange(1, 20) * 2}),
    ], ignore_index=True)
    test = weekly.loc[weekly["week_start"].isin(weeks[13:15])].copy()
    prior = test["StockCode"].map({"00123": 1, "00456": 2})
    test["last_week"] = test["units_sold"] - prior
    test["random_forest"] = test["units_sold"] + 2
    test["lstm"] = test["units_sold"] + 3
    test["fold"] = test["week_start"].map({weeks[13]: 1, weeks[14]: 2})
    return weekly, test


class BaselineTests(unittest.TestCase):
    def test_baselines_use_only_earlier_sales_and_exact_seasonal_date(self):
        weekly, predictions = comparison_fixture()
        scored = baselines.add_baselines(weekly, predictions, seasonal_lag=13)
        self.assertEqual(scored["moving_average_4w"].tolist(), [10.5, 11.5, 21.0, 23.0])
        self.assertEqual(scored["seasonal_naive"].iloc[:2].tolist(), [0, 1])
        self.assertTrue(pd.isna(scored["seasonal_naive"].iloc[2]))
        self.assertEqual(scored["seasonal_naive"].iloc[3], 2)

    def test_scoring_uses_same_rows_per_scope_and_reports_unavailable_season(self):
        weekly, predictions = comparison_fixture()
        scored = baselines.add_baselines(weekly, predictions, seasonal_lag=13)
        summary = baselines.comparison_scores(scored)
        all_rows = summary.loc[summary["scope"].eq("all_test_rows")].set_index("model")
        overlap = summary.loc[summary["scope"].eq("seasonal_overlap")].set_index("model")
        self.assertEqual(all_rows["test_rows"].tolist(), [4, 4, 4, 4])
        self.assertEqual(overlap["test_rows"].tolist(), [3, 3, 3, 3, 3])
        self.assertAlmostEqual(all_rows.loc["last_week", "mae"], 1.5)
        self.assertAlmostEqual(overlap.loc["last_week", "mae"], 4 / 3)

        annual = baselines.add_baselines(weekly, predictions, seasonal_lag=52)
        self.assertTrue(annual["seasonal_naive"].isna().all())
        self.assertEqual(set(baselines.comparison_scores(annual)["scope"]), {"all_test_rows"})

    def test_cli_uses_verified_backtest_outputs_and_detects_changes(self):
        weekly, predictions = comparison_fixture()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            run = root / "backtest"
            run.mkdir()
            source = root / "weekly.csv"
            prediction_path = run / "backtest_predictions.csv"
            weekly.to_csv(source, index=False)
            predictions.to_csv(prediction_path, index=False)
            (run / "run_manifest.json").write_text(json.dumps({
                "schema_version": 1, "model": "backtest",
                "training_settings": {"horizon_weeks": 1},
                "inputs": {"dataset": {"sha256": sha256(source)}},
                "outputs": {prediction_path.name: {"sha256": sha256(prediction_path)}},
            }), encoding="utf-8")
            flags = ["baselines", "--input", str(source), "--backtest-dir", str(run)]
            output = root / "baseline-run"
            cli.main([*flags, "--output-dir", str(output)])
            coverage = pd.read_csv(output / "baseline_coverage.csv")
            self.assertEqual(coverage["test_rows"].tolist(), [2, 2])
            self.assertEqual(coverage["seasonal_rows"].tolist(), [1, 2])
            manifest = json.loads((output / "run_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["training_settings"]["seasonal_lag_weeks"], 13)
            self.assertEqual(manifest["inputs"]["backtest_predictions"]["sha256"], sha256(prediction_path))

            prediction_path.write_text("altered", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "prediction hash differs"):
                baselines.verify_forecast_run(source, prediction_path, run / "run_manifest.json", "backtest")
