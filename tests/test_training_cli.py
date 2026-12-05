import contextlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from joblib import load
import pandas as pd

from test_training import weekly_fixture
from training import cli
from training.inputs import read_comparison


class TrainingCliTests(unittest.TestCase):
    def test_forest_exports_reloadable_model_and_shared_holdout(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "weekly.csv"
            output = root / "runs" / "forest"
            weekly_fixture().to_csv(source, index=False)
            cli.main(["random-forest", "--input", str(source), "--output-dir", str(output)])

            model = load(output / "weekly_random_forest_v1.joblib")
            self.assertEqual(model.n_estimators, 50)
            predictions = read_comparison(output / "weekly_demand_test_predictions.csv")
            self.assertEqual(len(predictions), 8)
            self.assertTrue(predictions["StockCode"].eq("00123").all())
            self.assertEqual(set(predictions), {
                "StockCode", "week_start", "units_sold", "last_week", "random_forest",
            })
            self.assertTrue((output / "weekly_demand_validation_metrics.csv").is_file())
            scores = pd.read_csv(output / "weekly_demand_test_metrics.csv")
            self.assertEqual(scores["model"].tolist(), ["last_week", "random_forest"])

    def test_lstm_dispatch_passes_comparison_and_does_not_publish_failed_run(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "weekly.csv"
            comparison = root / "comparison.csv"
            source.touch()
            comparison.touch()
            output = root / "lstm"

            def fail_after_export(source_path, staged, comparison_path):
                self.assertEqual(source_path, source)
                self.assertEqual(comparison_path, comparison)
                (staged / "weekly_lstm_v1.keras").touch()
                raise RuntimeError("training failed")

            with patch.dict(cli.COMMANDS, {"lstm": (fail_after_export, source)}):
                with self.assertRaisesRegex(RuntimeError, "training failed"):
                    cli.main([
                        "lstm", "--output-dir", str(output), "--comparison", str(comparison),
                    ])
            self.assertFalse(output.exists())
            self.assertEqual(set(root.iterdir()), {source, comparison})

    def test_existing_output_is_rejected_before_training(self):
        with TemporaryDirectory() as directory:
            output = Path(directory)
            sentinel = output / "existing.joblib"
            sentinel.write_text("existing model", encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                cli.main(["kmeans", "--output-dir", str(output)])
            self.assertEqual(error.exception.code, 2)
            self.assertIn("output directory already exists", stderr.getvalue())
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "existing model")
