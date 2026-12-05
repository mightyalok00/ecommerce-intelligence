import unittest

import pandas as pd
from scipy.sparse import csr_matrix

from training.recommender import recommend
from training.recommender_candidates import METHOD, recency_rankers


class RecencyCandidateTests(unittest.TestCase):
    def test_recent_source_can_outrank_an_older_stronger_link(self):
        codes = ["A", "B", "C", "D"]
        model = {
            "products": codes, "product_index": dict(zip(codes, range(4))),
            "history": {"1": ["A", "B"]}, "descriptions": {},
            "popular": codes, "support": dict.fromkeys(codes, 3),
            "similarity": csr_matrix([[0, 0, 0.9, 0], [0, 0, 0, 0.6], [0, 0, 0, 0], [0, 0, 0, 0]]),
        }
        train = pd.DataFrame({
            "CustomerID": [1, 1, 1], "StockCode": ["A", "B", "B"],
            "InvoiceDate": pd.to_datetime(["2021-01-01", "2021-01-02", "2021-03-31"]),
        })
        candidate = recency_rankers(model, train, pd.Timestamp("2021-04-01"))[METHOD]
        self.assertEqual([row["stock_code"] for row in recommend(model, 1, 2)], ["C", "D"])
        self.assertEqual([row["stock_code"] for row in candidate(1, 2)], ["D", "C"])
        self.assertEqual(candidate(99, 2), recommend(model, 99, 2, popularity_only=True))
