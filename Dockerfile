FROM python:3.12-slim
WORKDIR /service
ENV PYTHONUNBUFFERED=1 TF_CPP_MIN_LOG_LEVEL=2
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY api ./api
COPY mcp_server ./mcp_server
COPY deploy ./deploy
COPY .streamlit ./.streamlit
COPY import/online_retail.tsv ./import/online_retail.tsv
COPY data/processed/weekly_product_demand.csv ./data/processed/weekly_product_demand.csv
COPY artifacts ./artifacts
COPY reports ./reports
CMD ["python", "deploy/run.py"]
