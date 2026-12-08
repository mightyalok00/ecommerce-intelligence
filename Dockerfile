# Keep installation tooling out of the runtime image.
FROM ubuntu:24.04 AS builder
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends python3.12 python3.12-venv ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY requirements.txt ./
RUN python3.12 -m venv /opt/retail-venv \
    && /opt/retail-venv/bin/python -m pip install --no-cache-dir -r requirements.txt \
    && /opt/retail-venv/bin/python -m pip check

FROM ubuntu:24.04 AS forecast-api
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends python3.12 ca-certificates libstdc++6 libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin retail
COPY --from=builder /opt/retail-venv /opt/retail-venv
ENV PATH="/opt/retail-venv/bin:${PATH}" HOME=/home/retail PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 TF_CPP_MIN_LOG_LEVEL=2
WORKDIR /service
COPY app ./app
COPY api ./api
COPY mcp_server ./mcp_server
COPY data/processed/weekly_product_demand.csv ./data/processed/weekly_product_demand.csv
COPY reports/lstm_test_metrics.csv reports/customer_segment_profiles.csv reports/popular_products.csv reports/customer_recommendations.csv reports/mysql_monthly_net_sales.csv reports/retailgpt.md reports/forecast_engineering.md reports/forecast_promotion.md reports/recommender_evaluation.md reports/customer_segment_stability.md ./reports/
COPY artifacts/weekly_random_forest_v1.joblib artifacts/weekly_lstm_v1.keras artifacts/weekly_lstm_scaler_v1.joblib ./artifacts/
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
