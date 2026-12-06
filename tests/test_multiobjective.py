import unittest
import numpy as np
import pandas as pd
from app.multiobjective import optimize, evaluate_horizon, independent_gate, correction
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
                              "actual":10,"baseline":12,"forest":11,"lstm":10,"volume":i}
                             for day in days for i in range(250)])
        result = evaluate_horizon(frame,1)
        self.assertEqual(result["status"],"shadow_only")
        self.assertLess(result["selection_end"],result["calibration_end"])
        self.assertLess(result["calibration_end"],result["assessment_start"])
        self.assertFalse(independent_gate({"historical_gate":True},fresh_data_verified=True)["promote"])

    def test_sparse_horizon(self):
        frame = pd.DataFrame({"target":pd.date_range("2020-01-01",periods=2)})
        self.assertEqual(evaluate_horizon(frame,8)["status"],"insufficient_dates")
