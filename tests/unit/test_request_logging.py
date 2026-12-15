import asyncio
import json
import logging
from uuid import UUID

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from src.observability.request_logging import RequestLoggingMiddleware, request_id, logger


@pytest.fixture
def client(caplog, monkeypatch):
    monkeypatch.setattr(logger, "propagate", True)
    caplog.set_level(logging.INFO, logger=logger.name)
    app = FastAPI()
    app.add_middleware(RequestLoggingMiddleware)

    @app.get("/employee/{employee_id}")
    def profile(employee_id: str):
        return {"trace": request_id.get()}

    @app.get("/denied")
    def denied():
        raise HTTPException(403)

    @app.get("/crash")
    def crash():
        raise RuntimeError("private error message")

    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


def records(caplog):
    return [json.loads(r.message) for r in caplog.records if r.name == logger.name]


def test_trace_header(client, caplog):
    response = client.get("/employee/E001")
    trace = response.headers["X-Request-ID"]
    assert UUID(trace).hex == trace
    assert response.json()["trace"] == trace
    assert records(caplog)[-1]["request_id"] == trace


def test_unique_ids(client):
    assert client.get("/employee/E001").headers["X-Request-ID"] != client.get("/employee/E001").headers["X-Request-ID"]


def test_sensitive_data_not_logged(client, caplog):
    client.get("/employee/private-employee?secret=private-query", headers={"Authorization":"Bearer private-token", "X-Request-ID":"untrusted-id"})
    record = records(caplog)[-1]
    assert record["route"] == "/employee/{employee_id}"
    assert not any(value in json.dumps(record) for value in ("private-employee", "private-query", "private-token", "untrusted-id"))


def test_latency_and_success(client, caplog):
    assert client.get("/employee/E001").status_code == 200
    record = records(caplog)[-1]
    assert record["status_code"] == 200
    assert record["duration_ms"] >= 0
    assert record["failed"] is False


def test_denied_status(client, caplog):
    assert client.get("/denied").status_code == 403
    assert records(caplog)[-1]["status_code"] == 403


def test_failure_sanitized(client, caplog):
    assert client.get("/crash").status_code == 500
    record = records(caplog)[-1]
    assert record["failed"] is True
    assert record["status_code"] == 500
    assert "private error message" not in json.dumps(record)


def test_unmatched_route_redacted(client, caplog):
    assert client.get("/private-path").status_code == 404
    assert records(caplog)[-1]["route"] == "unmatched"


def test_context_reset():
    async def run():
        async def app(scope, receive, send):
            assert request_id.get() is not None
            raise RuntimeError("test")
        async def noop(*args):
            pass
        prior = request_id.set("outer")
        try:
            with pytest.raises(RuntimeError):
                await RequestLoggingMiddleware(app)({"type":"http", "method":"GET"}, noop, noop)
            assert request_id.get() == "outer"
        finally:
            request_id.reset(prior)
    asyncio.run(run())
