import unittest

import pandas as pd

from training.inputs import TrainingInputError
from training.promotion import evaluate_promotion, evaluate_with_fallback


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


    def test_fallback_scores_every_reference_row(self):
        predictions = self.reference.iloc[:2].assign(experimental_lstm=11)
        result, routed = evaluate_with_fallback(self.reference, predictions)
        self.assertEqual(result["fallback_rows"], 1)
        self.assertEqual(result["candidate_rows"], 2)
        self.assertAlmostEqual(result["standalone_coverage"], 2 / 3)
        self.assertEqual(result["uncovered_test_rows"], 0)
        self.assertEqual(routed["experimental_lstm"].tolist(), [11, 11, 20])
        self.assertEqual(routed["used_fallback"].tolist(), [False, False, True])
        self.assertEqual(result["decision"], "awaiting_operational_evidence")

    def test_fallback_cannot_hide_bad_full_reference_error(self):
        reference = self.reference.assign(lstm=[20, 20, 100])
        predictions = reference.iloc[:2].assign(experimental_lstm=11)
        result, _ = evaluate_with_fallback(reference, predictions)
        status = {gate["gate"]: gate["status"] for gate in result["checks"]}
        self.assertEqual(status["coverage"], "pass")
        self.assertEqual(status["rmse"], "fail")
        self.assertEqual(result["decision"], "hold")

    def test_fallback_rejects_invalid_candidate_values(self):
        predictions = self.reference.iloc[:2].assign(experimental_lstm=[11, float("nan")])
        with self.assertRaisesRegex(TrainingInputError, "finite and nonnegative"):
            evaluate_with_fallback(self.reference, predictions)

    def test_fallback_rejects_duplicate_keys(self):
        predictions = pd.concat([self.reference.iloc[:1]] * 2).assign(experimental_lstm=11)
        with self.assertRaisesRegex(TrainingInputError, "duplicate forecast keys"):
            evaluate_with_fallback(self.reference, predictions)
