import unittest

import pandas as pd

from training.demand_features import weekly_features


class DemandFeatureTests(unittest.TestCase):
    def test_feature_values_match_the_rolling_reference_across_products(self):
        weeks = pd.date_range("2020-12-21", periods=7, freq="W-MON")
        weekly = pd.DataFrame({
            "StockCode": ["00123"] * 7 + ["00456"] * 6,
            "week_start": weeks.tolist() + weeks.delete(2).tolist(),
            "units_sold": [0, 2, 4, 8, 16, 32, 64, 100, 200, 300, 400, 500, 600],
        }).sample(frac=1, random_state=42)
        original = weekly.copy()
        expected = weekly.sort_values(["StockCode", "week_start"]).copy()
        groups = expected.groupby("StockCode")
        sales = groups["units_sold"]
        expected["lag_1"] = sales.shift(1)
        expected["lag_4"] = sales.shift(4)
        expected["previous_4_mean"] = sales.transform(lambda series: series.shift(1).rolling(4).mean())
        expected["month"] = expected["week_start"].dt.month
        expected["iso_week"] = expected["week_start"].dt.isocalendar().week

        pd.testing.assert_frame_equal(weekly_features(weekly), expected, check_exact=True)
        elapsed = expected["week_start"] - groups["week_start"].shift(4)
        lag_columns = ["lag_1", "lag_4", "previous_4_mean"]
        expected[lag_columns] = expected[lag_columns].where(elapsed.eq(pd.Timedelta(weeks=4)))
        pd.testing.assert_frame_equal(
            weekly_features(weekly, require_contiguous_history=True), expected, check_exact=True,
        )
        pd.testing.assert_frame_equal(weekly, original)
