import contextlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pandas as pd

from test_training import weekly_fixture
from training import cli, inputs


class TrainingInputTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def csv(self, frame, name="weekly.csv"):
        source = self.root / name
        frame.to_csv(source, index=False)
        return source

    def test_weekly_preserves_stock_codes_and_missing_lag_history(self):
        source = self.csv(weekly_fixture())
        frame = inputs.read_weekly(source)
        self.assertEqual(frame.loc[0, "StockCode"], "00123")
        self.assertEqual(frame.loc[0, "week_start"], pd.Timestamp("2020-01-06"))
        self.assertTrue(pd.isna(frame.loc[0, "lag_4"]))

    def test_weekly_rejects_malformed_dates_and_duplicate_product_weeks(self):
        frame = weekly_fixture()
        invalid_dates = frame.assign(week_start="bad-date")
        duplicates = pd.concat([frame, frame.iloc[:1]])
        for invalid, message in (
            (invalid_dates, "invalid or missing date in week_start"),
            (frame.assign(week_start=45200), "invalid or missing date in week_start"),
            (duplicates, r"duplicate key \(StockCode, week_start\)"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(
                inputs.TrainingInputError, rf"weekly.csv: {message}",
            ):
                inputs.read_weekly(self.csv(invalid))

    def test_comparison_requires_both_forecast_columns(self):
        holdout = weekly_fixture().tail(8)[["StockCode", "week_start", "units_sold"]]
        source = self.csv(holdout, "comparison.csv")
        with self.assertRaisesRegex(
            inputs.TrainingInputError, "comparison.csv: missing required columns: last_week, random_forest",
        ):
            inputs.read_comparison(source)

    def test_rfm_rejects_duplicates_and_nonfinite_features(self):
        frame = pd.DataFrame({"CustomerID": [10, 10], "recency_days": [1, 2],
                              "frequency": [2, 3], "monetary": [15, 25]})
        with self.assertRaisesRegex(inputs.TrainingInputError, r"duplicate key \(CustomerID\)"):
            inputs.read_rfm(self.csv(frame, "rfm.csv"))
        frame = frame.assign(CustomerID=[10, 11], monetary=[15, float("inf")])
        with self.assertRaisesRegex(inputs.TrainingInputError, "expected a finite number in monetary"):
            inputs.read_rfm(self.csv(frame, "rfm.csv"))

    def test_retail_preserves_repeated_lines_and_identifies_invalid_invoice_dates(self):
        source = self.root / "retail.xlsx"
        sale = {"InvoiceNo": "1", "StockCode": "10000", "CustomerID": None,
                "InvoiceDate": pd.Timestamp("2020-01-01"), "Description": "Product",
                "Quantity": 1, "UnitPrice": 2}
        pd.DataFrame([sale, sale]).to_excel(source, index=False)
        frame = inputs.read_retail(source)
        self.assertTrue(frame["CustomerID"].isna().all())
        self.assertEqual(frame.duplicated().tolist(), [False, True])

        pd.DataFrame([sale, dict(sale, InvoiceDate="invalid")]).to_excel(source, index=False)
        with self.assertRaisesRegex(inputs.TrainingInputError, "invalid or missing date in InvoiceDate"):
            inputs.read_retail(source)

    def test_cli_rejects_invalid_input_before_fitting_or_publishing(self):
        source = self.csv(weekly_fixture().drop(columns="lag_4"))
        output = self.root / "forest"
        stderr = io.StringIO()
        with patch("training.random_forest.select_depth") as select_depth:
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                cli.main(["random-forest", "--input", str(source), "--output-dir", str(output)])
        self.assertEqual(error.exception.code, 2)
        self.assertIn(f"{source}: missing required columns: lag_4", stderr.getvalue())
        select_depth.assert_not_called()
        self.assertFalse(output.exists())
