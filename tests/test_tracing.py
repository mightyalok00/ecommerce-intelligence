import unittest
import re
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from api.tracing import TraceRequests


app = FastAPI()
app.add_middleware(TraceRequests)


@app.get("/echo")
async def echo(request: Request):
    return request.state.request_id


class TracingTests(unittest.TestCase):
    def test_correlation(self):
        with TestClient(app) as client:
            result = client.get("/echo", headers={"X-Request-ID": "abc-42"})
            assert result.json() == result.headers["x-request-id"] == "abc-42"
            assert re.fullmatch(r"app;dur=[0-9.]+", result.headers["server-timing"])


    def test_rejections(self):
        with TestClient(app) as client:
            for headers in [{}, {"x-request-id": "x"*65}, {"x-request-id": "bad id"},
                            [("x-request-id", "a"), ("x-request-id", "b")]]:
                r = client.get("/missing", headers=headers)
                assert r.status_code == 404
                assert re.fullmatch("[a-f0-9]{32}", r.headers["x-request-id"])
                assert "server-timing" in r.headers


    def test_concurrent(self):
        with TestClient(app) as client, ThreadPoolExecutor(max_workers=8) as pool:
            def fetch(i):
                r = client.get("/echo")
                assert r.json() == r.headers["x-request-id"]
                return r.json()
            assert len(set(pool.map(fetch, range(100)))) == 100
