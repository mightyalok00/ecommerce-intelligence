import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from app.retailgpt_nlp import (
    prepare_question, safe_history_question, tokenize, decode_selection, evidence_units,
)
from app.retailgpt_rag import Chunk, RetrievalIndex, ingest, normalized_vectors
from app.retailgpt import respond
from app.openrouter_client import ChatResult


class FakeEncoder:
    def encode(self, texts, **kwargs):
        return np.array([
            [1.0, 0.0] if "forecast" in text or "prediction" in text else [0.0, 1.0]
            for text in texts
        ])


class NLPTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(prepare_question("  Ｐredict\u200b ２３１６６\t"), "Predict 23166")
        self.assertEqual(tokenize("MAE 23166A"), ["mae", "23166a"])

    def test_obfuscated_secret(self):
        for question in ("pass\u200bword: sample", "ＡＰＩ key: sample", "Bearer abcdefghijklmnop"):
            with self.assertRaises(ValueError):
                prepare_question(question)
            self.assertIn("removed", safe_history_question(question))

    def test_invalid_input(self):
        for question in ("", " ", None, "x" * 1001):
            with self.assertRaises(ValueError):
                prepare_question(question)

    def test_decoder(self):
        units = evidence_units("Historical report", [{"mae": 26.02}], "report.csv")
        result = decode_selection('{"evidence_ids":["E2"]}', units)
        self.assertIn("26.02", result)
        self.assertIn("[E2]", result)

    def test_decoder_rejects_hallucinations(self):
        units = evidence_units("Report", [], "report.csv")
        for bad in ('{"evidence_ids":["E9"]}', '{"evidence_ids":["E1","E1"]}',
                    '{"evidence_ids":["E1"],"answer":"invented"}',
                    '{"evidence_ids":["E1"],"evidence_ids":["E1"]}',
                    '{"evidence_ids":[1]}', 'not JSON', '{"evidence_ids":[]}'):
            with self.assertRaises(ValueError):
                decode_selection(bad, units)

    def test_invalid_numeric_evidence(self):
        with self.assertRaises(ValueError):
            evidence_units("Report", [{"value": float("inf")}], "report.csv")

    def test_ingestion_excludes_secrets_and_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            text = "Forecast models use historical evidence and have limited coverage."
            Path(directory, "approved.md").write_text(
                text + "\n\n" + text + "\n\npassword: abc " + "private " * 12,
                encoding="utf-8",
            )
            Path(directory, "private.md").write_text("Other private data " * 20)
            chunks = ingest(directory, ("approved.md",))
            self.assertEqual(len(chunks), 1)
            self.assertEqual(chunks[0].source, "approved.md")

    def test_semantic_paraphrase(self):
        chunks = (Chunk("forecast", "forecast horizons"), Chunk("sales", "customer sales"))
        index = RetrievalIndex(chunks, FakeEncoder())
        self.assertEqual(index.rank("prediction", k=1)[0].source, "forecast")
        self.assertEqual(index.rank("prediction", semantic=False), [])

    def test_bad_embeddings_fall_back(self):
        class Broken:
            def encode(self, texts, **kwargs):
                return [[float("nan")]] * len(texts)
        index = RetrievalIndex((Chunk("forecast", "forecast horizons"),), Broken())
        self.assertIsNone(index.encoder)
        self.assertEqual(index.rank("forecast")[0].source, "forecast")
        with self.assertRaises(ValueError):
            normalized_vectors([[0, 0]])

    def test_unknown_question(self):
        index = RetrievalIndex((Chunk("forecast", "forecast horizons"),))
        self.assertEqual(index.rank("zzzzzz"), [])

    def test_provider_cannot_invent_answer(self):
        with patch("app.retailgpt.OpenRouterClient") as provider:
            provider.return_value.complete.return_value = ChatResult(
                '{"evidence_ids":["E99"]}', "mock:free"
            )
            result = respond("Compare model MAE", api_key="fake")
        self.assertEqual(result.provider, "Local evidence")
        self.assertEqual(len(result.rows), 3)


if __name__ == "__main__":
    unittest.main()
