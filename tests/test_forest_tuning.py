import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pandas as pd

from test_backtest import weekly_fixture
from training import cli, tuning
from training.backtest import build_features, split_fold


class ForestTuningTests(unittest.TestCase):
    def test_search_scans_only_training_and_validation_rows(self):
        train, validation, _ = split_fold(build_features(weekly_fixture()))
        trial = self

        class Candidate:
            def __init__(self, depth, leaf, fraction):
                self.settings = (depth, leaf, fraction)

            def fit(self, x, y):
                trial.assertEqual(x.index.tolist(), train.index.tolist())
                trial.assertEqual(y.index.tolist(), train.index.tolist())

            def predict(self, x):
                trial.assertEqual(x.index.tolist(), validation.index.tolist())
                error = 0 if self.settings == (14, 4, 0.6) else 2
                return validation["units_sold"].to_numpy() + error

        def make_forest(depth, *, min_samples_leaf, max_features):
            return Candidate(depth, min_samples_leaf, max_features)

        with patch("training.tuning.forest.make_forest", side_effect=make_forest):
            selected, scores = tuning.select_candidate(train, validation)
        self.assertEqual(len(scores), 8)
        self.assertEqual(scores["selected"].sum(), 1)
        self.assertEqual((selected["max_depth"], selected["min_samples_leaf"], selected["max_features"]),
                         (14, 4, 0.6))
        self.assertEqual(selected["validation_mae"], 0)

    def test_cli_exports_refits_and_paired_test_scores(self):
        weekly = weekly_fixture()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "weekly.csv"
            output = root / "tuning"
            weekly.to_csv(source, index=False)
            with patch("training.tuning.forest.fit_and_score",
                       wraps=tuning.forest.fit_and_score) as refit:
                cli.main(["tune-forest", "--input", str(source), "--output-dir", str(output)])

            predictions = pd.read_csv(output / "forest_tuning_predictions.csv", dtype={"StockCode": str})
            search = pd.read_csv(output / "forest_tuning_search.csv")
            windows = pd.read_csv(output / "forest_tuning_windows.csv")
            summary = pd.read_csv(output / "forest_tuning_summary.csv").set_index("model")
            self.assertFalse(predictions.duplicated(["StockCode", "week_start"]).any())
            self.assertEqual(predictions.groupby("fold").size().tolist(), [8, 8, 8])
            self.assertTrue(predictions["StockCode"].eq("00123").all())
            self.assertEqual(search.groupby("fold").size().tolist(), [8, 8, 8])
            for call, window in zip(refit.call_args_list, windows.itertuples(index=False), strict=True):
                train, validation, test, depth = call.args
                self.assertLess(train["week_start"].max(), validation["week_start"].min())
                self.assertLess(validation["week_start"].max(), test["week_start"].min())
                self.assertEqual(depth, window.max_depth)
                self.assertEqual(call.kwargs, {
                    "min_samples_leaf": window.min_samples_leaf, "max_features": window.max_features,
                })
                minimum = search.loc[search["fold"].eq(window.fold), "validation_mae"].min()
                self.assertAlmostEqual(window.validation_mae, minimum)
            self.assertEqual(summary.loc["moving_average_4w", "mae"], 2.5)
            manifest = json.loads((output / "run_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["training_settings"]["selection_metric"], "validation_mae")
            self.assertEqual(manifest["training_settings"]["folds"], 3)
