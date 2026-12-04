import logging
import os
from datetime import date, datetime, timezone
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from anyio import fail_after

from api.mysql_reports import run_report
from app.forecasting import MODEL_VERSIONS, forecast, weekly_demand

app = FastAPI(title="Retail Intelligence Forecast API", version="1.0")
logger = logging.getLogger(__name__)


class ForecastRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    stock_code: str = Field(pattern=r"^[0-9]{5}[A-Za-z]*$", max_length=32)
    model: Literal["Last week", "Random Forest", "LSTM"] = "LSTM"
    weeks: int = Field(default=1, ge=1, le=8, strict=True)


class WeeklyPrediction(BaseModel):
    week_start: date
    units_sold: float


class ForecastResponse(BaseModel):
    stock_code: str
    model: str
    model_version: str
    last_observed_week: date
    predicted_at: datetime
    predictions: list[WeeklyPrediction]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict", response_model=ForecastResponse)
def predict(request: ForecastRequest):
    try:
        weekly = weekly_demand()
        history = weekly.loc[weekly["StockCode"].eq(request.stock_code)].sort_values("week_start")
        if history.empty:
            raise HTTPException(404, "Stock code is not in the forecast dataset.")
        if len(history) < 4:
            raise HTTPException(422, "At least four recorded weeks are required.")
        result = forecast(history, request.model, request.weeks)
    except (OSError, ImportError, ValueError):
        logger.exception("Forecast artifacts or data could not be used")
        raise HTTPException(503, "Forecast data or model is unavailable.") from None

    return ForecastResponse(
        stock_code=request.stock_code,
        model=request.model,
        model_version=MODEL_VERSIONS[request.model],
        last_observed_week=history["week_start"].max().date(),
        predicted_at=datetime.now(timezone.utc),
        predictions=[
            WeeklyPrediction(week_start=row.week_start.date(), units_sold=row.units_sold)
            for row in result.itertuples(index=False)
        ],
    )


@app.get("/reports/{report}")
async def mysql_report(report: Literal["monthly-sales", "top-products"]):
    if os.getenv("RETAIL_MCP_ENABLED") != "1":
        raise HTTPException(503, "MySQL MCP reports are disabled on this server.")
    tool, arguments = {
        "monthly-sales": ("monthly_sales", {}),
        "top-products": ("top_products", {"limit": 10}),
    }[report]
    try:
        with fail_after(20):
            rows = await run_report(tool, arguments)
    except Exception:
        logger.exception("MySQL MCP report failed")
        raise HTTPException(503, "MySQL MCP report is unavailable.") from None
    return {"source": "MySQL MCP", "rows": rows}
