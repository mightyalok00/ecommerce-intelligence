from api.tracing import TraceRequests
import logging
import os
import secrets
from datetime import date, datetime, timedelta, timezone
from time import perf_counter
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field

from anyio import fail_after

from api.metrics import PredictionMetrics
from api.retailgpt_routes import router as retailgpt_router
from api.mysql_reports import run_report
from app.forecasting import MODEL_VERSIONS, forecast, weekly_demand

app = FastAPI(title="Retail Intelligence Forecast API", version="1.0")
app.include_router(retailgpt_router)
logger = logging.getLogger(__name__)
prediction_metrics = PredictionMetrics()
REPORT_TIMEOUT_SECONDS = 20


class ForecastRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    stock_code: str = Field(pattern=r"^[0-9]{5}[A-Za-z]*$", max_length=32)
    model: Literal["Last week", "Random Forest", "LSTM"] = "LSTM"
    weeks: int = Field(default=1, ge=1, le=8, strict=True)


class WeeklyPrediction(BaseModel):
    week_start: date
    units_sold: float = Field(ge=0, allow_inf_nan=False)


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


@app.middleware("http")
async def track_forecast(request: Request, call_next):
    if request.method != "POST" or request.url.path != "/predict":
        return await call_next(request)
    start = perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        version = getattr(request.state, "model_version", "unassigned")
        prediction_metrics.record(version, status, (perf_counter() - start) * 1000)


@app.middleware("http")
async def _enterprise_access(request: Request, call_next):
    mode = os.getenv("RETAIL_API_ACCESS_MODE", "demo")
    path = request.url.path
    if mode == "demo" or path == "/health":
        return await call_next(request)
    if mode != "private":
        return JSONResponse({"detail": "Invalid access configuration."}, status_code=503)

    tokens = {role: os.getenv(f"RETAIL_API_{role.upper()}_TOKEN", "")
              for role in ("admin", "analyst", "viewer")}
    if any(len(token) < 32 for token in tokens.values()) or len(set(tokens.values())) != 3:
        return JSONResponse({"detail": "Private access is not configured."}, status_code=503)
    supplied = request.headers.get("authorization", "").encode("utf-8")
    role = next((name for name, token in tokens.items()
                 if secrets.compare_digest(supplied, ("Bearer " + token).encode("utf-8"))), None)
    if role is None:
        return JSONResponse({"detail": "Authentication required."}, status_code=401,
                            headers={"WWW-Authenticate": "Bearer"})
    allowed = {"admin": {"/ready", "/metrics", "/metrics/prometheus", "/predict", "/chat", "/reports/monthly-sales", "/reports/top-products"},
               "analyst": {"/ready", "/predict", "/chat", "/reports/monthly-sales", "/reports/top-products"},
               "viewer": {"/ready"}}
    if path not in allowed[role]:
        return JSONResponse({"detail": "Permission denied."}, status_code=403)
    return await call_next(request)


@app.get("/metrics/prometheus")
async def _prometheus_metrics():
    return PlainTextResponse(prediction_metrics.prometheus(),
                             media_type="text/plain; version=0.0.4")


def verified_prediction(history, model, weeks):
    result = forecast(history, model, weeks)
    last_week = history["week_start"].max().date()
    predictions = [
        WeeklyPrediction(week_start=row.week_start.date(), units_sold=row.units_sold)
        for row in result.itertuples(index=False)
    ]
    expected = [last_week + timedelta(weeks=offset) for offset in range(1, weeks + 1)]
    if [item.week_start for item in predictions] != expected:
        raise ValueError("Forecast returned an incomplete or misdated horizon.")
    return last_week, predictions


@app.get("/ready")
def readiness():
    try:
        data = weekly_demand()
        counts = data.groupby("StockCode").size()
        eligible = counts[counts.ge(4)]
        if eligible.empty:
            raise ValueError("No product has four forecast observations.")
        history = data.loc[data["StockCode"].eq(eligible.index[0])].sort_values("week_start")
        for model in MODEL_VERSIONS:
            verified_prediction(history, model, 1)
    except Exception:
        logger.exception("Forecast readiness check failed")
        raise HTTPException(503, "A forecast model or its input data is unavailable.") from None
    return {"status": "ready", "models": MODEL_VERSIONS}


@app.get("/metrics")
def metrics():
    return prediction_metrics.snapshot()


@app.post("/predict", response_model=ForecastResponse)
def predict(request: ForecastRequest, http_request: Request):
    http_request.state.model_version = MODEL_VERSIONS[request.model]
    try:
        weekly = weekly_demand()
        history = weekly.loc[weekly["StockCode"].eq(request.stock_code)].sort_values("week_start")
    except Exception:
        logger.exception("Forecast data could not be read")
        raise HTTPException(503, "Forecast data or model is unavailable.") from None

    if history.empty:
        raise HTTPException(404, "Stock code is not in the forecast dataset.")
    if len(history) < 4:
        raise HTTPException(422, "At least four recorded weeks are required.")
    try:
        last_week, predictions = verified_prediction(history, request.model, request.weeks)
    except TimeoutError:
        logger.warning("Forecast model timed out", exc_info=True)
        raise HTTPException(504, "Forecast calculation timed out.") from None
    except Exception:
        logger.exception("Forecast model could not provide a valid prediction")
        raise HTTPException(503, "Forecast data or model is unavailable.") from None

    return ForecastResponse(
        stock_code=request.stock_code,
        model=request.model,
        model_version=MODEL_VERSIONS[request.model],
        last_observed_week=last_week,
        predicted_at=datetime.now(timezone.utc),
        predictions=predictions,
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
        with fail_after(REPORT_TIMEOUT_SECONDS):
            rows = await run_report(tool, arguments)
    except TimeoutError:
        logger.warning("MySQL MCP report timed out", exc_info=True)
        raise HTTPException(504, "MySQL MCP report timed out.") from None
    except Exception:
        logger.exception("MySQL MCP report failed")
        raise HTTPException(503, "MySQL MCP report is unavailable.") from None
    return {"source": "MySQL MCP", "rows": rows}


# Register last to include early HTTP rejections in traces.
app.add_middleware(TraceRequests)
