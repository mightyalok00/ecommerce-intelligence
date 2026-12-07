import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from scripts.evaluate_fresh_forecast import evaluate, high_volume_forecast, read_sales


class FreshForecastTests(unittest.TestCase):
    def test_rejects_invalid_product_weeks(self):
        header = "StockCode,week_start,units_sold\n"
        for rows in (
            "00123,2020-01-06,5\n00123,2020-01-06,4\n",
            "00123,2020-01-07,5\n",
            "00123,2020-01-06,-1\n",
            "00123,2020-01-06,inf\n",
            ",2020-01-06,5\n",
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                read_sales((header + rows).encode())

    def test_rejects_assessment_inside_historical_dataset(self):
        weekly = read_sales(b"StockCode,week_start,units_sold\n00123,2011-12-05,1\n")
        with self.assertRaisesRegex(ValueError, "2011-12-12"):
            evaluate(weekly, pd.Timestamp("2011-12-05"))

    @patch("scripts.evaluate_fresh_forecast.forecast_batch")
    def test_scores_matched_rows_at_all_horizons(self, forecast):
        dates = pd.date_range("2020-01-06", periods=13, freq="7D")
        weekly = pd.DataFrame(
            [("00123", day, i) for i, day in enumerate(dates)]
            + [("00999", dates[4], 50)],
            columns=["StockCode", "week_start", "units_sold"],
        )
        forecast.side_effect = lambda history, origin, method, weeks: np.repeat(
            history[:, -1:], weeks, axis=1
        )
        result = evaluate(weekly, dates[4])
        np.testing.assert_array_equal(forecast.call_args_list[0].args[0], [[0, 1, 2, 3]])
        self.assertEqual(forecast.call_args_list[0].args[1], dates[3])
        self.assertEqual(result["1"]["observed_rows"], 10)
        self.assertEqual(result["1"]["excluded_missing_history"], 1)
        self.assertEqual(result["1"]["matched_incumbent_coverage"], 1)
        self.assertEqual(result["8"]["origins"], 2)
        self.assertEqual(result["8"]["status"], "scored")
        self.assertEqual(result["8"]["metrics"]["lstm"]["mae"], 8)
        self.assertFalse(result["8"]["accuracy_gate"])

    def test_frozen_high_volume_rule_uses_mean_at_cutoff_and_median_above(self):
        np.testing.assert_allclose(high_volume_forecast(np.array([
            [0, 1, 2, 256],
            [0, 1, 2, 257],
        ])), [64.75, 1.5])

    @patch("scripts.evaluate_fresh_forecast.forecast_batch")
    def test_scores_the_selected_candidate(self, forecast):
        dates = pd.date_range("2020-01-06", periods=6, freq="7D")
        weekly = pd.DataFrame({
            "StockCode": "00123", "week_start": dates,
            "units_sold": [5, 5, 5, 250, 5, 5],
        })
        forecast.side_effect = lambda history, origin, method, weeks: np.repeat(
            history[:, -1:], weeks, axis=1
        )
        result = evaluate(weekly, dates[4], "volume-median-v1")
        self.assertEqual(result["1"]["metrics"]["candidate"]["mae"], 0)
        self.assertEqual(result["1"]["metrics"]["moving_average"]["mae"], 61.25)

    @patch("scripts.evaluate_fresh_forecast.forecast_batch")
    def test_reports_unscorable_horizons_without_faking_zeros(self, forecast):
        weekly = read_sales(b"StockCode,week_start,units_sold\n00123,2020-01-06,1\n00123,2020-02-03,2\n")
        result = evaluate(weekly, pd.Timestamp("2020-02-03"))
        self.assertEqual(result["1"]["observed_rows"], 1)
        self.assertEqual(result["1"]["paired_rows"], 0)
        self.assertEqual(result["8"]["status"], "insufficient_data")
        forecast.assert_not_called()


if __name__ == "__main__":
    unittest.main()
