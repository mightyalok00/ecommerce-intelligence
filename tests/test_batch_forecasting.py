import unittest

import numpy as np
import pandas as pd

from app.forecasting import MODEL_VERSIONS, forecast, forecast_batch


class BatchForecastTests(unittest.TestCase):
    def test_batch_matches_individual_forecasts_across_a_year_boundary(self):
        dates = pd.date_range(end="2011-12-26", periods=4, freq="W-MON")
        recent = np.array([[0, 0, 0, 0], [10, 0, 14, 21], [560, 430, 800, 78]])
        for method in MODEL_VERSIONS:
            with self.subTest(method=method):
                batch = forecast_batch(recent, dates[-1], method, 8)
                self.assertEqual(batch.shape, (3, 8))
                self.assertTrue(np.isfinite(batch).all())
                self.assertTrue((batch >= 0).all())
                np.testing.assert_allclose(
                    batch[:, :1], forecast_batch(recent, dates[-1], method, 1),
                    rtol=1e-5, atol=0.001,
                )
                for position, values in enumerate(recent):
                    history = pd.DataFrame({"week_start": dates, "units_sold": values})
                    result = forecast(history, method, 8)
                    self.assertEqual(result.iloc[0]["week_start"], pd.Timestamp("2012-01-02"))
                    np.testing.assert_allclose(batch[position], result["units_sold"], rtol=1e-5, atol=0.001)

    def test_persistence_clips_negative_sales_and_repeats_the_latest_value(self):
        actual = forecast_batch([[9, 8, 7, -5], [1, 2, 3, 4]], pd.Timestamp("2011-12-26"), "Last week", 3)
        np.testing.assert_array_equal(actual, [[0, 0, 0], [4, 4, 4]])
