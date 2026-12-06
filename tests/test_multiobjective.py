import unittest
import numpy as np
import pandas as pd
from app.multiobjective import optimize, evaluate_horizon, independent_gate, correction, sparse_sales_forecast
from app.adaptive_engine import scores


class MultiObjectiveTests(unittest.TestCase):
    def test_constraints(self):
        y = np.arange(100, dtype=float)
        x = np.column_stack([y+2, y+3, np.maximum(0,y-2)])
        w = optimize(y,x)
        self.assertAlmostEqual(w.sum(),1)
        self.assertTrue((w>=0).all())
        self.assertLessEqual(scores(y,x@w)["rmse"],2.00001)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            optimize([1],[[1,np.nan,2]])

    def test_correction(self):
        self.assertEqual(correction([4,5,6],[3,4,5]),1)

    def test_temporal_split(self):
        days = pd.date_range("2020-01-06",periods=8,freq="7D")
        frame = pd.DataFrame([{"target": day,"origin":day-pd.Timedelta(weeks=1),
                              "actual":10,"baseline":12,"forest":11,"lstm":10,"moving_average":10,
                              "sparse_sales":10,"zero_weeks":i % 5,"volume":i}
                             for day in days for i in range(250)])
        result = evaluate_horizon(frame,1)
        self.assertEqual(result["status"],"shadow_only")
        self.assertEqual(result["moving_average"], {"mae": 0.0, "rmse": 0.0})
        for dimension in ("volume", "zero_sales_weeks"):
            cohorts = result["breakdown"][dimension]
            self.assertEqual(sum(group["rows"] for group in cohorts.values()), result["rows"][2])
            self.assertTrue(all("moving_average" in group["metrics"] for group in cohorts.values()))
        self.assertLess(result["selection_end"],result["calibration_end"])
        self.assertLess(result["calibration_end"],result["assessment_start"])
        self.assertFalse(independent_gate({"historical_gate":True},fresh_data_verified=True)["promote"])

    def test_volume_router_uses_selection_cutoff_on_paired_assessment_rows(self):
        days = pd.date_range("2020-01-06", periods=8, freq="7D")
        frame = pd.DataFrame([
            {"target": day, "origin": day - pd.Timedelta(weeks=1), "actual": 10,
             "baseline": 13, "forest": 13, "lstm": 10 if low else 14,
             "moving_average": 14 if low else 10, "sparse_sales": 12, "zero_weeks": 0,
             "volume": 1 if low else (9 if day < days[2] else 20)}
            for day in days
            for low in (True, False)
            for _ in range(125)
        ])
        scored = evaluate_horizon(frame, 1)
        route = scored["metrics"]["volume_baseline_router"]
        self.assertEqual(route["selection_median_units"], 5)
        self.assertEqual(route["assessment_lstm_rows"], 375)
        self.assertEqual(route["assessment_moving_average_rows"], 375)
        self.assertEqual(route["mae"], 0)
        self.assertEqual(route["rmse"], 0)
        self.assertTrue(route["historical_gate"])
        self.assertFalse(independent_gate(route)["promote"])

    def test_sparse_forecast_weights_recent_sales_occurrence(self):
        result = sparse_sales_forecast([
            [0, 0, 0, 0],
            [10, 0, 0, 0],
            [0, 0, 0, 10],
            [10, 0, 0, 30],
            [4, 8, 12, 0],
        ])
        np.testing.assert_allclose(result, [0, 1, 4, 10, 6])
        with self.assertRaises(ValueError):
            sparse_sales_forecast([[0, 1, 2, -1]])

    def test_sparse_horizon(self):
        frame = pd.DataFrame({"target":pd.date_range("2020-01-01",periods=2)})
        self.assertEqual(evaluate_horizon(frame,8)["status"],"insufficient_dates")
