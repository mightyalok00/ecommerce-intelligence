"""Loopback-only forecast API. Resolve champion on each request."""
from functools import lru_cache
import threading

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from scripts.lifecycle import history, load, resolve, tracker

app = FastAPI(title="Retail registry inference")
lock = threading.Lock()


class Demand(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    units: list[float] = Field(min_length=4, max_length=4)


@lru_cache(maxsize=1)
def client():
    return tracker()[1]


@lru_cache(maxsize=1)
def model(version, directory):
    return load(directory)


def active():
    try:
        version, folder = resolve(client(), "champion")
        return version.version, model(version.version, folder)
    except Exception as exc:
        raise HTTPException(503, "Verified champion unavailable") from exc


@app.get("/ready")
def ready():
    with lock:
        version, _ = active()
    return {"version": version}


@app.post("/forecast")
def forecast(data: Demand):
    try:
        values = history(data.units)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    with lock:
        version, predict = active()
        return {"version": version, "next_week_units": float(predict([values])[0])}

