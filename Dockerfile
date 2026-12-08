FROM python:3.12-slim-bookworm AS forecast-api
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /service
ENV PYTHONUNBUFFERED=1 TF_CPP_MIN_LOG_LEVEL=2
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY api ./api
COPY mcp_server ./mcp_server
COPY data/processed/weekly_product_demand.csv ./data/processed/weekly_product_demand.csv
COPY reports/lstm_test_metrics.csv reports/customer_segment_profiles.csv reports/popular_products.csv reports/customer_recommendations.csv reports/mysql_monthly_net_sales.csv reports/retailgpt.md reports/forecast_engineering.md reports/forecast_promotion.md reports/recommender_evaluation.md reports/customer_segment_stability.md ./reports/
COPY artifacts/weekly_random_forest_v1.joblib artifacts/weekly_lstm_v1.keras artifacts/weekly_lstm_scaler_v1.joblib ./artifacts/
RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin retail
ENV HOME=/home/retail
USER 10001:10001
CMD ["sh", "-c", "exec python -m uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

FROM forecast-api AS dashboard
COPY training ./training
COPY deploy ./deploy
COPY .streamlit ./.streamlit
COPY import/online_retail.tsv ./import/online_retail.tsv
COPY artifacts ./artifacts
COPY reports ./reports
CMD ["python", "deploy/run.py"]
