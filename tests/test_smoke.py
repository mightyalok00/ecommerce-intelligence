import json
import math
import socket
import threading
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import AsyncMock, patch

import pandas as pd
import uvicorn
from streamlit.testing.v1 import AppTest

from api.main import app

ROOT = Path(__file__).resolve().parents[1]


class ForecastApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        cls.addClassCleanup(listener.close)
        cls.base_url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()

        def stop_server():
            server.should_exit = True
            worker.join(timeout=10)

        cls.addClassCleanup(stop_server)
        deadline = time.monotonic() + 10
        while not server.started and worker.is_alive() and time.monotonic() < deadline:
            time.sleep(0.05)
        if not server.started:
            raise RuntimeError("FastAPI did not start.")

    def predict(self, **payload):
        request = Request(
            self.base_url + "/predict",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        return urlopen(request, timeout=60)

    def test_saved_models_return_two_weeks(self):
        for model in ("Last week", "Random Forest", "LSTM"):
            with self.subTest(model=model), self.predict(stock_code="23166", model=model, weeks=2) as response:
                forecast = json.load(response)
                self.assertEqual(response.status, 200)
                self.assertEqual(forecast["model"], model)
                self.assertTrue(forecast["model_version"])
                self.assertTrue(forecast["predicted_at"])
                self.assertEqual(len(forecast["predictions"]), 2)
                for week in forecast["predictions"]:
                    self.assertTrue(math.isfinite(week["units_sold"]))
                    self.assertGreaterEqual(week["units_sold"], 0)

    def test_mysql_reports_require_explicit_enablement(self):
        with patch.dict("os.environ", {"RETAIL_MCP_ENABLED": "0"}):
            with self.assertRaises(HTTPError) as error:
                urlopen(self.base_url + "/reports/monthly-sales", timeout=5)
        self.assertEqual(error.exception.code, 503)
        error.exception.close()

    def test_mysql_reports_call_the_fixed_mcp_tools(self):
        results = [{"month": "2011-11", "net_sales": 1461756.25}]
        cases = [
            ("monthly-sales", "monthly_sales", {}),
            ("top-products", "top_products", {"limit": 10}),
        ]
        for route, tool, arguments in cases:
            with self.subTest(route=route), patch.dict("os.environ", {"RETAIL_MCP_ENABLED": "1"}):
                with patch("api.main.run_report", new=AsyncMock(return_value=results)) as run:
                    with urlopen(self.base_url + "/reports/" + route, timeout=5) as response:
                        self.assertEqual(json.load(response), {"source": "MySQL MCP", "rows": results})
                    run.assert_awaited_once_with(tool, arguments)

    def test_readiness_checks_saved_models(self):
        with urlopen(self.base_url + "/ready", timeout=60) as response:
            result = json.load(response)
        self.assertEqual(result["status"], "ready")
        self.assertEqual(set(result["models"]), {"Last week", "Random Forest", "LSTM"})

    def test_metrics_record_success_and_error(self):
        def metrics():
            with urlopen(self.base_url + "/metrics", timeout=5) as response:
                return json.load(response)

        before = metrics()
        with self.predict(stock_code="23166", model="Last week", weeks=1) as response:
            self.assertEqual(response.status, 200)
        with self.assertRaises(HTTPError) as error:
            self.predict(stock_code="99999", model="Last week", weeks=1)
        error.exception.close()
        after = metrics()
        self.assertEqual(after["requests"] - before["requests"], 2)
        self.assertEqual(after["errors"] - before["errors"], 1)
        self.assertTrue(any(
            item["model_version"] == "last_week_v1" and item["status"] == 200
            and item["mean_latency_ms"] >= 0
            for item in after["by_model_and_status"]
        ))

    def test_invalid_and_unknown_inputs(self):
        cases = [
            ({"stock_code": "23166", "weeks": 0}, 422),
            ({"stock_code": "23166", "model": "unknown"}, 422),
            ({"stock_code": "99999"}, 404),
        ]
        for payload, expected in cases:
            with self.subTest(payload=payload), self.assertRaises(HTTPError) as error:
                self.predict(**payload)
            self.assertEqual(error.exception.code, expected)
            error.exception.close()


class SubmissionChecks(unittest.TestCase):
    def test_dashboard_opens_with_the_saved_snapshot(self):
        with patch.dict("os.environ", {"MYSQL_PASSWORD": ""}):
            dashboard = AppTest.from_file(str(ROOT / "app" / "app.py")).run(timeout=30)
        self.assertFalse(list(dashboard.exception))
        metrics = {metric.label: metric.value for metric in dashboard.metric}
        self.assertEqual(metrics["Net sales"], "£9,769,872.05")
        self.assertEqual(metrics["Purchase orders"], "19,960")

    def test_saved_forecast_comparison(self):
        reports = ROOT / "reports"
        predictions = pd.read_csv(reports / "lstm_test_predictions.csv")
        metrics = pd.read_csv(reports / "lstm_test_metrics.csv").set_index("model")
        self.assertEqual(len(predictions), 30171)
        self.assertEqual(predictions["week_start"].nunique(), 8)
        for model in ("last_week", "random_forest", "lstm"):
            error = predictions[model] - predictions["units_sold"]
            self.assertAlmostEqual(error.abs().mean(), metrics.loc[model, "mae"], places=5)
            self.assertAlmostEqual(math.sqrt(error.pow(2).mean()), metrics.loc[model, "rmse"], places=5)
