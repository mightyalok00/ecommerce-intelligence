import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


class DashboardExplanationTests(unittest.TestCase):
    def open_page(self, page):
        dashboard = AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=45)
        dashboard.session_state["retail_page"] = page
        dashboard.run()
        self.assertFalse(list(dashboard.exception))
        self.assertFalse(list(dashboard.error))
        return dashboard

    def test_forecast_explains_selected_model_and_horizon(self):
        def predict(_url, *, json, timeout):
            response = Mock()
            response.json.return_value = {
                "predicted_at": "2026-12-05T10:00:00Z",
                "model_version": "test-model",
                "predictions": [
                    {"week_start": date.strftime("%Y-%m-%d"), "units_sold": 10}
                    for date in pd.date_range("2011-12-05", periods=json["weeks"], freq="W-MON")
                ],
            }
            return response

        with patch("requests.post", side_effect=predict), patch.dict("os.environ", {"MYSQL_PASSWORD": ""}):
            dashboard = self.open_page("Demand forecasting")
            dashboard.selectbox[1].set_value("Random Forest")
            dashboard.slider[0].set_value(8)
            dashboard.run()
        self.assertFalse(list(dashboard.exception))
        self.assertFalse(list(dashboard.error))
        self.assertIn("Historical error at week 8", [heading.value for heading in dashboard.subheader])
        self.assertEqual(len(dashboard.dataframe[0].value), 8)
        scores = pd.read_csv(ROOT / "reports/forecast_horizon_metrics.csv")
        expected = scores.query("horizon == 8 and volume_group == 'all' and model == 'Random Forest'").iloc[0]
        self.assertTrue(any(f"{expected.mae:.2f} units" in item.value for item in dashboard.markdown))
        self.assertTrue(any("earlier estimates into later weeks" in item.value for item in dashboard.caption))

    def test_recommendations_explain_the_fallback_and_linked_purchase(self):
        dashboard = self.open_page("Recommendations")
        popular = dashboard.dataframe[0].value
        self.assertEqual(popular["Source"].unique().tolist(), ["Popularity fallback"])
        self.assertTrue(popular["Past purchase"].eq("—").all())

        dashboard.selectbox[0].set_value("12346").run()
        self.assertFalse(list(dashboard.exception))
        linked = dashboard.dataframe[0].value
        expected = pd.read_csv(ROOT / "reports/customer_recommendations.csv", dtype=str)
        expected = expected.loc[expected["customer_id"].eq("12346")].head(5)
        self.assertEqual(linked["Stock code"].tolist(), expected["stock_code"].tolist())
        self.assertEqual(linked.iloc[0]["Source"], "Bought together")
        self.assertEqual(linked.iloc[0]["Past purchase"], "23166")
