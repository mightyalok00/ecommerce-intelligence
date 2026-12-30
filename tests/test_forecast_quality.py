import unittest
from app.forecast_quality import evaluate


class QualityTest(unittest.TestCase):
    row = dict(StockCode="A", week_start="2026-01-05", units_sold=4,
               last_week=3, random_forest=4, lstm=6)

    def test_alert_and_weighting(self):
        report = evaluate([self.row, dict(self.row, StockCode="B"),
                           dict(self.row, week_start="2026-01-12", lstm=4)])
        self.assertTrue(report["weekly"]["2026-01-05"]["review"])
        self.assertFalse(report["weekly"]["2026-01-12"]["review"])
        self.assertAlmostEqual(report["overall"]["lstm"]["mae"], 4 / 3)
        self.assertEqual(report["overall"]["last_week"]["bias"], -1)
        self.assertEqual(report["overall"]["random_forest"]["rmse"], 0)

    def test_invalid_batches(self):
        for batch in ([], [self.row, self.row], [dict(self.row, lstm="nan")],
                      [dict(self.row, week_start="2026-01-06")]):
            with self.assertRaises(ValueError):
                evaluate(batch)
