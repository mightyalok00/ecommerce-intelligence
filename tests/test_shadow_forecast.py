"""Check prospective forecast capture, immutable snapshots, and matched scoring."""

from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from scripts import shadow_forecast


class ShadowForecastTests(unittest.TestCase):
    def setUp(self):
        self.origin = pd.Timestamp("2020-01-27")
        self.recorded = datetime(2020, 2, 3, 0, 5, tzinfo=timezone.utc)
        self.history = pd.DataFrame({
            "StockCode": ["00123"] * 4,
            "week_start": pd.date_range("2020-01-06", periods=4, freq="7D"),
            "units_sold": [5, 5, 5, 250],
        })

    def test_rejects_lookahead_or_late_capture(self):
        with self.assertRaisesRegex(ValueError, "first target Monday"):
            shadow_forecast.capture(
                self.history, self.origin, datetime(2020, 2, 4, tzinfo=timezone.utc)
            )
        with self.assertRaisesRegex(ValueError, "after the forecast origin"):
            shadow_forecast.capture(self.history, self.origin - pd.Timedelta(weeks=1), self.recorded)

    @patch("scripts.shadow_forecast.forecast_batch")
    def test_scores_logged_predictions_without_reforecasting(self, forecast):
        forecast.return_value = np.full((1, 8), 12.0)
        first = shadow_forecast.capture(self.history, self.origin, self.recorded)
        self.assertEqual(len(first), 8)
        self.assertTrue(first["candidate"].eq(5).all())
        second_origin = self.origin + pd.Timedelta(weeks=1)
        second_history = self.history.assign(week_start=self.history.week_start + pd.Timedelta(weeks=1))
        second = shadow_forecast.capture(second_history, second_origin, self.recorded + pd.Timedelta(weeks=1))

        with TemporaryDirectory() as temp:
            first_path, second_path = (Path(temp) / name for name in ("first.json", "second.json"))
            shadow_forecast.write_snapshot(first_path, first, b"history 1", self.recorded)
            shadow_forecast.write_snapshot(
                second_path, second, b"history 2", self.recorded + pd.Timedelta(weeks=1)
            )
            initial = first_path.read_bytes()
            with self.assertRaises(FileExistsError):
                shadow_forecast.write_snapshot(first_path, first, b"overwrite", self.recorded)
            self.assertEqual(first_path.read_bytes(), initial)

            actuals = pd.DataFrame({
                "StockCode": ["00123", "00123"],
                "week_start": [self.origin + pd.Timedelta(weeks=n) for n in (1, 2)],
                "units_sold": [5, 5],
            })
            results = shadow_forecast.score_snapshots([first_path, second_path], actuals)
            json.dumps(results, allow_nan=False)
            self.assertTrue(results["1"]["accuracy_gate"])
            self.assertEqual(results["1"]["metrics"]["lstm"]["mae"], 7)
            self.assertEqual(results["2"]["awaiting_actuals"], 1)
            self.assertIsNone(results["2"]["accuracy_gate"])
            self.assertEqual(results["8"]["status"], "insufficient_data")
            self.assertEqual(forecast.call_count, 2)
            with self.assertRaisesRegex(ValueError, "overlapping"):
                shadow_forecast.score_snapshots([first_path, first_path], actuals)


if __name__ == "__main__":
    unittest.main()
