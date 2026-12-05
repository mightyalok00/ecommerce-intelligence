import unittest

import pandas as pd

from training.inputs import TrainingInputError
from training.promotion import evaluate_promotion


class ForecastPromotionTests(unittest.TestCase):
    def setUp(self):
        self.reference = pd.DataFrame({
            "StockCode": ["00123", "00124", "00125"],
            "week_start": [pd.Timestamp("2020-01-06")] * 3,
            "fold": [1, 1, 1], "units_sold": [10, 10, 10],
            "lstm": [20, 20, 20], "moving_average_4w": [16, 16, 16],
        })

    def test_good_accuracy_does_not_override_incomplete_coverage(self):
        predictions = self.reference.iloc[:2].assign(experimental_lstm=11)
        result = evaluate_promotion(self.reference, predictions)
        status = {gate["gate"]: gate["status"] for gate in result["checks"]}
        self.assertEqual(status["incumbent_mae"], "pass")
        self.assertEqual(status["baseline_mae"], "pass")
        self.assertEqual(status["coverage"], "fail")
        self.assertEqual(status["runtime"], "pending")
        self.assertEqual(result["uncovered_test_rows"], 1)
        self.assertEqual(result["decision"], "hold")

    def test_lower_mae_can_fail_the_rmse_gate(self):
        predictions = self.reference.assign(experimental_lstm=[10, 10, 22])
        result = evaluate_promotion(self.reference, predictions)
        status = {gate["gate"]: gate["status"] for gate in result["checks"]}
        self.assertEqual(status["baseline_mae"], "pass")
        self.assertEqual(status["rmse"], "fail")
        self.assertEqual(status["coverage"], "pass")

    def test_passing_offline_gates_still_requires_operational_evidence(self):
        predictions = self.reference.assign(experimental_lstm=11)
        result = evaluate_promotion(self.reference, predictions)
        self.assertEqual(result["decision"], "awaiting_operational_evidence")

    def test_rejects_inconsistent_comparators(self):
        predictions = self.reference.assign(experimental_lstm=11, moving_average_4w=13)
        with self.assertRaisesRegex(TrainingInputError, "must match the reference"):
            evaluate_promotion(self.reference, predictions)
