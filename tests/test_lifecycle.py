import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.forecast_quality import monitor, psi
from scripts.lifecycle import gate, history, records, verify


class LifecycleTests(unittest.TestCase):
    def sample(self, value):
        return [dict(StockCode=str(k), week_start="2026-01-05", last_week=value,
                     units_sold=10, random_forest=11, lstm=10) for k in range(100)]

    def test_shift_blocks_promotion(self):
        rows = self.sample(12)
        self.assertEqual(psi(rows, rows, "lstm"), 0)
        self.assertTrue(gate(monitor(rows, rows)))
        self.assertFalse(gate(monitor(self.sample(200), rows)))

    def test_worse_model_blocked(self):
        rows = self.sample(12)
        for row in rows:
            row["lstm"] = 15
        self.assertFalse(gate(monitor(rows, rows)))

    def test_request(self):
        for values in ([1], [True, 1, 2, 3], [1, 2, -1, 4], [1, 2, 3, float("inf")]):
            with self.assertRaises(ValueError):
                history(values)

    def test_bad_snapshot(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "outcomes.csv"
            for row in ("A,2026-01-05,-1,0,1,2", " ,2026-01-05,1,0,1,2", "A,2026-01-05,1,0,1,nan"):
                path.write_text("StockCode,week_start,units_sold,last_week,random_forest,lstm\n" + row)
                with self.assertRaises(ValueError):
                    records(path)

    def test_bad_release(self):
        with TemporaryDirectory() as folder:
            (Path(folder) / "weekly_lstm_v1.keras").write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                verify(Path(folder))

