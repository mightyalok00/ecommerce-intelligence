import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, Mock, patch

import anyio
import pandas as pd
from fastapi.testclient import TestClient
from mcp.shared.exceptions import McpError
from mcp.types import ErrorData

from api.main import app
from api.mysql_reports import run_report
from app import forecasting


def sample_history():
    return pd.DataFrame({
        "StockCode": ["00001"] * 4,
        "week_start": pd.date_range("2024-01-01", periods=4, freq="W-MON"),
        "units_sold": [1, 2, 3, 4],
    })


class ForecastFailureTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_validation_rejects_boolean_horizon_and_extra_fields(self):
        for payload in ({"weeks": True}, {"extra": "unexpected"}):
            with self.subTest(payload=payload):
                self.assertEqual(self.client.post("/predict", json={"stock_code": "00001", **payload}).status_code, 422)

    def test_missing_artifact_leaves_health_up_and_prediction_and_readiness_unavailable(self):
        with TemporaryDirectory() as directory, patch.object(forecasting, "ARTIFACTS", Path(directory)):
            with patch("api.main.weekly_demand", return_value=sample_history()):
                self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
                self.assertEqual(self.client.get("/ready").status_code, 503)
                response = self.client.post("/predict", json={"stock_code": "00001", "model": "Random Forest"})
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.json(), {"detail": "Forecast data or model is unavailable."})
                self.assertEqual(self.client.post("/predict", json={
                    "stock_code": "00001", "model": "Last week",
                }).status_code, 200)

    def test_readiness_uses_any_eligible_product_and_recovers_after_startup(self):
        with patch("api.main.weekly_demand", side_effect=[sample_history().iloc[:3], sample_history()]):
            good = pd.DataFrame({"week_start": [pd.Timestamp("2024-01-29")], "units_sold": [4]})
            with patch("api.main.forecast", return_value=good) as model:
                self.assertEqual(self.client.get("/ready").status_code, 503)
                model.assert_not_called()
                self.assertEqual(self.client.get("/ready").status_code, 200)
                self.assertEqual(model.call_count, 3)

    def test_model_timeout_and_invalid_payloads_return_controlled_errors(self):
        with patch("api.main.weekly_demand", return_value=sample_history()):
            for output in (
                pd.DataFrame({"week_start": [pd.Timestamp("2024-01-29")], "units_sold": [float("nan")]}),
                pd.DataFrame({"week_start": [pd.Timestamp("2024-02-05")], "units_sold": [4]}),
            ):
                with patch("api.main.forecast", return_value=output):
                    self.assertEqual(self.client.post("/predict", json={"stock_code": "00001"}).status_code, 503)
            with patch("api.main.forecast", side_effect=TimeoutError("internal detail")):
                response = self.client.post("/predict", json={"stock_code": "00001"})
                self.assertEqual(response.status_code, 504)
                self.assertEqual(response.json(), {"detail": "Forecast calculation timed out."})

    def test_report_deadline_cancels_the_dependency_and_returns_504(self):
        cancelled = []

        async def slow_report(*_args):
            try:
                await anyio.sleep_forever()
            finally:
                cancelled.append(True)

        with patch.dict("os.environ", {"RETAIL_MCP_ENABLED": "1"}):
            with patch("api.main.REPORT_TIMEOUT_SECONDS", 0.01), patch(
                "api.main.run_report", new=AsyncMock(side_effect=slow_report),
            ):
                response = self.client.get("/reports/monthly-sales")
        self.assertEqual(response.status_code, 504)
        self.assertEqual(response.json(), {"detail": "MySQL MCP report timed out."})
        self.assertEqual(cancelled, [True])

    def test_mcp_read_timeout_is_normalized_after_session_cleanup(self):
        closed = []

        @asynccontextmanager
        async def transport(_params):
            yield Mock(), Mock()

        @asynccontextmanager
        async def session(*_args, **_kwargs):
            yield Mock(
                initialize=AsyncMock(),
                call_tool=AsyncMock(side_effect=McpError(ErrorData(code=408, message="MCP deadline"))),
            )
            closed.append(True)

        with patch("api.mysql_reports.stdio_client", transport), patch("api.mysql_reports.ClientSession", session):
            with self.assertRaises(TimeoutError):
                anyio.run(run_report, "monthly_sales", {})
        self.assertEqual(closed, [True])

    def test_malformed_weekly_file_is_rejected(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            path = base / "data/processed/weekly_product_demand.csv"
            path.parent.mkdir(parents=True)
            path.write_text("StockCode,week_start,units_sold\n00001,not-a-date,7\n", encoding="utf-8")
            with patch.object(forecasting, "ROOT", base):
                self.assertEqual(self.client.get("/ready").status_code, 503)
                self.assertEqual(self.client.post("/predict", json={"stock_code": "00001"}).status_code, 503)

    def test_file_removal_is_detected_even_after_model_load(self):
        with TemporaryDirectory() as directory, patch.object(forecasting, "ARTIFACTS", Path(directory)):
            artifact = Path(directory) / "weekly_random_forest_v1.joblib"
            artifact.touch()
            with patch.object(forecasting, "load", return_value=Mock()):
                forecasting.forecast_model("Random Forest")
                artifact.unlink()
                with self.assertRaises(FileNotFoundError):
                    forecasting.forecast_model("Random Forest")


class EnterpriseAccessTests(unittest.TestCase):
    def test_private_access_fails_closed_and_enforces_roles(self):
        with TestClient(app) as client:
            with patch.dict("os.environ", {"RETAIL_API_ACCESS_MODE": "private",
                                            "RETAIL_API_ADMIN_TOKEN": "",
                                            "RETAIL_API_ANALYST_TOKEN": "",
                                            "RETAIL_API_VIEWER_TOKEN": ""}):
                self.assertEqual(client.get("/health").status_code, 200)
                self.assertEqual(client.get("/metrics").status_code, 503)
                tokens = {f"RETAIL_API_{role.upper()}_TOKEN": role * 32
                          for role in ("admin", "analyst", "viewer")}
                with patch.dict("os.environ", tokens):
                    self.assertEqual(client.get("/metrics").status_code, 401)
                    for role in ("analyst", "viewer"):
                        headers = {"Authorization": "Bearer " + role * 32}
                        self.assertEqual(client.get("/metrics", headers=headers).status_code, 403)
                        self.assertEqual(client.get("/metrics/prometheus", headers=headers).status_code, 403)
                    headers = {"Authorization": "Bearer " + "admin" * 32}
                    self.assertEqual(client.get("/metrics", headers=headers).status_code, 200)
                    self.assertEqual(client.get("/metrics/prometheus", headers=headers).status_code, 200)
                    viewer = {"Authorization": "Bearer " + "viewer" * 32}
                    self.assertEqual(client.post("/predict", json={}, headers=viewer).status_code, 403)
                    analyst = {"Authorization": "Bearer " + "analyst" * 32}
                    self.assertEqual(client.post("/predict", json={}, headers=analyst).status_code, 422)

    def test_histogram_counts_and_legacy_snapshot(self):
        from api.metrics import PredictionMetrics

        metrics = PredictionMetrics()
        metrics.record("test", 200, 20)
        metrics.record("test", 200, 600)
        self.assertEqual(metrics.snapshot()["requests"], 2)
        payload = metrics.prometheus()
        self.assertIn('le="0.05"} 1', payload)
        self.assertIn('le="+Inf"} 2', payload)
        self.assertIn('retail_forecast_latency_seconds_sum{model_version="test",status="200"} 0.62', payload)
