import unittest

import pandas as pd

from training.inputs import TrainingInputError
from training.recommender_evaluation import evaluate_window, purchase_windows, ranking_metrics, summarize


class RecommenderEvaluationTests(unittest.TestCase):
    def test_windows_are_chronological_and_disjoint(self):
        dates = pd.date_range("2021-01-01", periods=100, freq="D")
        purchases = pd.DataFrame({"InvoiceDate": dates, "InvoiceNo": range(len(dates))})
        windows = list(purchase_windows(purchases))
        self.assertEqual([len(row[4]) for row in windows], [30, 30, 30])
        for _, start, stop, train, test in windows:
            self.assertLess(train["InvoiceDate"].max(), start)
            self.assertEqual(test["InvoiceDate"].min(), start)
            self.assertLess(test["InvoiceDate"].max(), stop)
        purchases.loc[10, "InvoiceNo"] = purchases.loc[9, "InvoiceNo"]
        with self.assertRaisesRegex(TrainingInputError, "splits an invoice"):
            list(purchase_windows(purchases))

    def test_novel_item_denominator_includes_new_products_and_rank_matters(self):
        early_hit = ranking_metrics(["B", "A"], {"B", "unseen-in-catalog"}, 5)
        late_hit = ranking_metrics(["A", "B"], {"B", "unseen-in-catalog"}, 5)
        self.assertEqual(early_hit["recall"], 0.5)
        self.assertEqual(early_hit["precision"], 0.2)
        self.assertGreater(early_hit["ndcg"], late_hit["ndcg"])

    def test_new_buyers_share_the_popularity_fallback(self):
        model = {
            "products": ["A", "B", "C"], "popular": ["B", "A", "C"],
            "history": {"1": ["A"]}, "support": {"A": 3, "B": 4, "C": 1}, "descriptions": {},
        }
        test = pd.DataFrame({"CustomerID": [1, 2], "StockCode": ["A", "B"]})
        details, coverage, excluded = evaluate_window(model, test)
        scores = summarize(details, coverage, ["group", "method", "k"])
        cold = scores.query("group == 'cold_start' and k == 5")
        self.assertEqual(excluded, 1)
        self.assertEqual(cold["recall"].tolist(), [1.0, 1.0])
        self.assertEqual(cold["recommendation_catalog_coverage"].tolist(), [1.0, 1.0])
