import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from app import forecasting
from app.monitoring import freshness, input_shift, record_forecast, score_forecasts

ROOT = Path(__file__).resolve().parents[1]


class MonitoringTests(unittest.TestCase):
    def test_freshness_handles_current_stale_future_and_missing_dates(self):
        today = date(2026, 12, 5)
        self.assertEqual(freshness(date(2026, 11, 21), today, 14), (14, "Current"))
        self.assertEqual(freshness(date(2026, 11, 20), today, 14), (15, "Stale"))
        self.assertEqual(freshness(date(2026, 12, 6), today, 14), (-1, "Future date"))
        self.assertEqual(freshness(None, today, 14), (None, "Missing"))

    def test_input_shift_uses_only_products_with_both_complete_histories(self):
        dates = pd.date_range("2020-01-06", periods=8, freq="W-MON")
        weekly = pd.DataFrame({"StockCode": ["00123"] * 8 + ["late"],
                               "week_start": list(dates) + [dates[-1]],
                               "units_sold": [0, 0, 4, 4, 8, 8, 8, 8, 1000]})
        shift = input_shift(weekly, dates[3])
        self.assertEqual(shift["products"], 1)
        self.assertEqual(shift["volume_change"], 3)
        self.assertEqual(shift["zero_change"], -0.5)
        self.assertTrue(shift["volume_alert"] and shift["zero_alert"])
        self.assertIsNone(input_shift(weekly.iloc[:4], dates[3]))

    def test_scoring_keeps_unmatched_rows_pending_and_accepts_zero_actuals(self):
        log = {}
        origin, target, later = pd.date_range("2020-01-06", periods=3, freq="W-MON")
        predictions = pd.DataFrame({"week_start": [target, later], "units_sold": [3, 4]})
        record_forecast(log, "00123", "LSTM", origin, predictions)
        record_forecast(log, "00123", "LSTM", origin, predictions.assign(units_sold=100))
        weekly = pd.DataFrame({"StockCode": ["00123", "another"], "week_start": [target, later],
                               "units_sold": [0, 1]})
        self.assertEqual(score_forecasts(log, weekly.iloc[:0])[1], 2)
        metrics, pending = score_forecasts(log, weekly)
        self.assertEqual(pending, 1)
        self.assertEqual(metrics.iloc[0]["mae"], 3)
        self.assertEqual(metrics.iloc[0]["bias"], 3)

    def test_weekly_snapshot_cache_refreshes_when_actuals_arrive(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            path = base / "data/processed/weekly_product_demand.csv"
            path.parent.mkdir(parents=True)
            header = "StockCode,week_start,units_sold\n"
            path.write_text(header + "00123,2020-01-06,12\n", encoding="utf-8")
            with patch.object(forecasting, "ROOT", base):
                self.assertEqual(len(forecasting.weekly_demand()), 1)
                path.write_text(header + "00123,2020-01-06,12\n00123,2020-01-13,11\n", encoding="utf-8")
                self.assertEqual(len(forecasting.weekly_demand()), 2)

    def test_dashboard_shows_historical_snapshot_and_pending_session_error(self):
        dashboard = AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=45)
        dashboard.session_state["retail_page"] = "Model monitoring"
        dashboard.run()
        self.assertFalse(list(dashboard.exception))
        self.assertTrue(any("Weekly sales snapshot: Stale" in item.value for item in dashboard.markdown))
        self.assertTrue(any("matching recorded sales yet" in item.value for item in dashboard.info))
        self.assertTrue(any("Matched " in item.value for item in dashboard.caption))
