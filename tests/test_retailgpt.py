import os
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from api.main import app
from app.retailgpt import Reply, intent, respond
from app.openrouter_client import ChatResult, OpenRouterError


class RetailGPTTests(unittest.TestCase):
    def test_intents(self):
        for question, expected in [
            ("Predict 23166 for 8 weeks", "forecast"),
            ("Top products by revenue", "top_products"),
            ("Customer segments", "segments"),
            ("Compare model MAE", "metrics"),
            ("Monthly net sales", "monthly_sales"),
            ("Recommend products for customer 17850", "recommendations"),
        ]:
            self.assertEqual(intent(question), expected)

    def test_local_metrics(self):
        result = respond("Compare model MAE", use_llm=False)
        self.assertEqual(result.source, "lstm_test_metrics.csv")
        self.assertEqual(len(result.rows), 3)
        self.assertIn("26.02 MAE and 95.85 RMSE", result.answer)
        self.assertIn("28.95 MAE and 97.45 RMSE", result.answer)

    def test_monthly_sales(self):
        with patch("app.retailgpt.mcp_rows", return_value=None):
            result = respond("Monthly sales", use_llm=False)
        self.assertEqual(len(result.rows), 13)
        self.assertEqual(result.chart, "monthly")

    def test_provider_only_receives_evidence(self):
        with patch("app.retailgpt.OpenRouterClient") as provider:
            provider.return_value.complete.return_value = ChatResult('{"evidence_ids":["E1","E2","E3"]}', "mock:free")
            result = respond("Compare model MAE private phrase", api_key="fake")
            sent = str(provider.return_value.complete.call_args)
        self.assertNotIn("private phrase", sent)
        self.assertEqual(result.provider, "mock:free")
        self.assertIn("26.02 MAE", result.answer)
        self.assertNotIn("[E", result.answer)
        self.assertNotIn("{", result.answer)

    def test_customer_results_stay_local(self):
        with patch("app.retailgpt.evidence", return_value=(Reply("Local customer", "report"), False)), \
                patch("app.retailgpt.OpenRouterClient") as provider:
            respond("Recommend for customer 17850", api_key="fake")
        provider.assert_not_called()

    def test_live_reports_stay_local(self):
        with patch("app.retailgpt.mcp_rows", return_value=[{"month": "2011-11", "net_sales": 10}]), \
                patch("app.retailgpt.OpenRouterClient") as provider:
            result = respond("Monthly sales", api_key="fake")
        self.assertEqual(result.source, "MySQL MCP")
        provider.assert_not_called()

    def test_offline_provider_fallback(self):
        with patch("app.retailgpt.OpenRouterClient", side_effect=OpenRouterError("quota", "safe")):
            result = respond("Compare model MAE")
        self.assertEqual(len(result.rows), 3)
        self.assertIn("local evidence", result.answer)

    def test_rate_limit_preserves_local_evidence(self):
        with patch("app.retailgpt.OpenRouterClient", side_effect=OpenRouterError("rate_limited", "safe")):
            result = respond("Compare model MAE")
        self.assertEqual(result.provider, "Local evidence")
        self.assertEqual(len(result.rows), 3)
        self.assertIn("free models are rate-limited", result.answer)

    def test_secret_and_length(self):
        self.assertEqual(respond("password: secretvalue").source, "Input validation")
        self.assertEqual(respond("x" * 1001).source, "Input validation")

    def test_provider_secret_output_rejected(self):
        with patch("app.retailgpt.OpenRouterClient") as provider:
            provider.return_value.complete.return_value = ChatResult("password: example-secret", "mock:free")
            result = respond("Compare model MAE", api_key="fake")
        self.assertNotIn("example-secret", result.answer)
        self.assertEqual(result.provider, "Local evidence")

    def test_forecast_horizon(self):
        self.assertEqual(respond("Predict 23166 for 9 weeks").source, "Forecast input validation")

    def test_chat_api_disabled_and_authenticated(self):
        with TestClient(app) as client:
            with patch.dict(os.environ, {"RETAILGPT_API_TOKEN": ""}):
                self.assertEqual(client.post("/chat", json={"question": "Sales"}).status_code, 503)
            with patch.dict(os.environ, {"RETAILGPT_API_TOKEN": "test-token"}):
                self.assertEqual(client.post("/chat", json={"question": "Sales"}).status_code, 401)
                with patch("api.retailgpt_routes.respond", return_value=Reply("Answer", "test")):
                    response = client.post("/chat", headers={"Authorization": "Bearer test-token"},
                                           json={"question": "Sales", "use_llm": False})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["answer"], "Answer")
                self.assertEqual(client.post("/chat", headers={"Authorization": "Bearer test-token"},
                                             json={"question": "Sales", "model": "paid"}).status_code, 422)


if __name__ == "__main__":
    unittest.main()
