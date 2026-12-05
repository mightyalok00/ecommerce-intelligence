import unittest

import numpy as np
import pandas as pd

from training import lstm, random_forest, recommender, segmentation


def weekly_fixture():
    weeks = pd.date_range("2020-01-06", periods=28, freq="W-MON")
    weekly = pd.DataFrame({
        "StockCode": "00123",
        "week_start": weeks,
        "units_sold": np.arange(len(weeks)),
        "month": weeks.month,
        "iso_week": weeks.isocalendar().week.to_numpy(dtype=int),
    })
    sales = weekly["units_sold"]
    weekly["lag_1"] = sales.shift(1)
    weekly["lag_4"] = sales.shift(4)
    weekly["previous_4_mean"] = sales.shift().rolling(4).mean()
    return weekly


class TrainingTests(unittest.TestCase):
    def test_segments_preserve_feature_order_and_profile_counts(self):
        rng = np.random.default_rng(42)
        features = np.vstack([rng.normal(center, 0.3, (12, 3)) for center in (2, 12, 22)])
        rfm = pd.DataFrame(features, columns=segmentation.FEATURES)
        rfm["CustomerID"] = range(len(rfm))
        _, scores = segmentation.score_clusters(rfm[segmentation.FEATURES])
        model, assigned, profile, count = segmentation.fit_segments(rfm, scores)
        self.assertEqual(scores["clusters"].tolist(), list(range(2, 9)))
        self.assertEqual(count, int(scores.loc[scores["silhouette"].idxmax(), "clusters"]))
        self.assertEqual(profile["customers"].sum(), len(rfm))
        np.testing.assert_array_equal(model.predict(rfm[segmentation.FEATURES]), assigned["segment"])

    def test_forest_selects_on_validation_and_scores_the_last_eight_weeks(self):
        weekly = weekly_fixture()
        train, validation, test = random_forest.split_weeks(weekly)
        self.assertEqual([len(train), len(validation), len(test)], [8, 8, 8])
        depth, validation_scores = random_forest.select_depth(train, validation)
        forest, predictions, scores = random_forest.fit_and_score(train, validation, test, depth)
        self.assertEqual(forest.max_depth, depth)
        self.assertEqual(validation_scores["model"].tolist(),
                         ["last_week", "forest_depth_8", "forest_depth_14"])
        self.assertEqual(predictions["week_start"].tolist(), weekly["week_start"].tail(8).tolist())
        self.assertTrue(predictions["StockCode"].eq("00123").all())
        self.assertEqual(scores.loc["last_week", "mae"], 1)

    def test_lstm_uses_training_history_and_requires_matching_holdout_actuals(self):
        weekly = weekly_fixture()
        comparison = weekly.tail(8)[["StockCode", "week_start", "units_sold"]].copy()
        comparison["last_week"] = weekly["lag_1"].tail(8)
        comparison["random_forest"] = comparison["last_week"]
        train, validation, test = lstm.prepare_holdout(weekly, comparison)
        np.testing.assert_array_equal(train[lstm.HISTORY_COLUMNS].iloc[0], [0, 1, 2, 3])
        with self.assertRaises(AssertionError):
            lstm.prepare_holdout(weekly, comparison.assign(units_sold=-1))

        model, scaler, history = lstm.fit_lstm(train, validation)
        self.assertEqual(scaler.mean_[0], train[lstm.HISTORY_COLUMNS].to_numpy().mean())
        self.assertEqual(model.input_shape, (None, 4, 1))
        self.assertIn("val_loss", history)
        scored, metrics = lstm.score_lstm(model, scaler, test, comparison)
        self.assertEqual(len(scored), len(test))
        self.assertTrue(scored["lstm"].ge(0).all())
        self.assertTrue(np.isfinite(metrics.loc["lstm"]).all())

    def test_recommender_deduplicates_baskets_and_excludes_owned_products(self):
        purchases = pd.DataFrame([
            ("1", "10000", 1, "2020-01-01"),
            ("2", "10000", 2, "2020-01-02"),
            ("2", "20000", 2, "2020-01-02"),
            ("2", "20000", 2, "2020-01-02"),
            ("3", "10000", None, "2020-01-03"),
            ("3", "20000", None, "2020-01-03"),
            ("4", "30000", 3, "2020-01-04"),
            ("5", "20000", 1, "2020-03-01"),
            ("6", "10000", 4, "2020-03-01"),
            ("C7", "40000", 1, "2020-03-01"),
        ], columns=["InvoiceNo", "StockCode", "CustomerID", "InvoiceDate"]).assign(
            Quantity=1, UnitPrice=1, Description="Product",
        )
        purchases["CustomerID"] = purchases["CustomerID"].astype("Int64")
        filtered, train, test, cutoff = recommender.purchase_holdout(purchases)
        model = recommender.fit_recommender(train)
        self.assertEqual(cutoff, pd.Timestamp("2020-02-01"))
        self.assertEqual(len(filtered), 9)
        self.assertEqual(model["support"]["20000"], 2)
        ranked = recommender.recommend(model, 1, k=2)
        self.assertEqual([(row["stock_code"], row["method"]) for row in ranked],
                         [("20000", "co_purchase"), ("30000", "popularity")])
        self.assertAlmostEqual(ranked[0]["score"], 2 / np.sqrt(6))
        self.assertEqual(recommender.recommend(model, None, k=1)[0]["stock_code"], "10000")
        metrics = recommender.evaluate_recommender(model, test)
        self.assertEqual(metrics.loc[("all", "co_purchase"), "customers"], 2)
        self.assertEqual(metrics.loc[("returning", "co_purchase"), "recall_at_10"], 1)
