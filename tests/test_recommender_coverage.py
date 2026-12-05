import unittest

import pandas as pd

from training.recommender_coverage import rerank_for_coverage
from training.recommender_evaluation import evaluate_window, summarize


class RecommendationCoverageTests(unittest.TestCase):
    def test_swap_preserves_first_five_and_uses_related_non_head_item(self):
        pool = [{"stock_code": str(i), "method": "co_purchase"} for i in range(13)]
        pool[10]["method"] = "popularity"
        result = rerank_for_coverage(pool, 10, {"1", "7", "9", "12"})
        self.assertEqual(result[:9], pool[:9])
        self.assertEqual(result[9], pool[11])
        self.assertEqual(rerank_for_coverage(pool, 5, {"1"}), pool[:5])

    def test_audit_counts_slots_and_rejects_duplicates_or_seen_items(self):
        products = list("ABCDEFGHIJK")
        model = {
            "products": products, "popular": products, "history": {"1": ["K"]},
            "descriptions": {}, "support": dict.fromkeys(products, 1),
        }
        test = pd.DataFrame({"CustomerID": [1], "StockCode": ["C"]})
        for bad_codes in (["A", "A"], ["K"]):
            with self.subTest(bad_codes=bad_codes), self.assertRaisesRegex(ValueError, "unique, unseen"):
                def bad_rank(_customer, _k):
                    return [{"stock_code": code} for code in bad_codes]

                evaluate_window(model, test, {"co_purchase": bad_rank})
        def rank(_customer, _k):
            return [{"stock_code": code} for code in ["A", "C", "D"]]

        details, coverage, _ = evaluate_window(model, test, {"co_purchase": rank}, audit_exposure=True)
        row = summarize(details, coverage, ["group", "method", "k"]).query(
            "group == 'returning' and method == 'co_purchase' and k == 10"
        ).iloc[0]
        self.assertEqual(row["listed_slots"], 3)
        self.assertAlmostEqual(row["top_decile_share"], 1 / 3)
        self.assertAlmostEqual(row["fill_rate"], 0.3)
