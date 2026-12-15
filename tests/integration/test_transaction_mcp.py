"""MCP protocol tests with simulated HTTP, plus real API authentication checks."""
import asyncio
import json
import time

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from fastmcp import Client

from src.mcp_servers.transaction_server import create_transaction_server


CREATE = {"project_id": "P001", "asset_id": "A002",
          "description": "GPU needed for project"}


def call(tool, arguments, handler, token="local-test-token"):
    async def run():
        server = create_transaction_server(token, transport=httpx.MockTransport(handler))
        async with Client(server) as client:
            return (await client.call_tool(tool, arguments)).data
    return asyncio.run(run())


def test_transaction_tool_discovery():
    async def run():
        async with Client(create_transaction_server("")) as client:
            tools = await client.list_tools()
            assert {t.name for t in tools} == {
                "create_gpu_request", "review_gpu_request", "allocate_gpu"}
            for tool in tools:
                props = tool.input_schema.get("properties", {})
                assert not {"actor_id", "employee_id", "role", "token", "authorization"} & set(props)
    asyncio.run(run())


@pytest.mark.parametrize("tool,args,path,body,code,status", [
    ("create_gpu_request", CREATE, "/transactions/requests", CREATE, 201, "pending"),
    ("review_gpu_request", {"ticket_id": 42, "stage": "manager", "decision": "approved"},
     "/transactions/requests/42/review", {"stage": "manager", "decision": "approved"}, 200, "pending"),
    ("allocate_gpu", {"ticket_id": 42}, "/transactions/requests/42/allocate", {}, 200, "completed"),
])
def test_forwarding(tool, args, path, body, code, status):
    seen = []
    def handler(request):
        seen.append(request)
        assert str(request.url) == "http://127.0.0.1:8000" + path
        assert request.method == "POST"
        assert request.headers["Authorization"] == "Bearer local-test-token"
        assert json.loads(request.content) == body
        return httpx.Response(code, json={"ticket_id": 42, "status": status})
    result = call(tool, args, handler)
    assert result == {"ok": True, "data": {"ticket_id": 42, "status": status}}
    assert len(seen) == 1
    assert "local-test-token" not in json.dumps(result)


def test_missing_credential_never_calls_api():
    def handler(request):
        pytest.fail("Unauthenticated request should not be sent")
    assert call("create_gpu_request", CREATE, handler, token="") == {
        "ok": False, "error": "authentication_required"}


@pytest.mark.parametrize("code,error", [
    (401, "authentication_required"), (403, "access_denied"),
    (409, "conflict"), (503, "outcome_unknown"), (302, "outcome_unknown"),
])
def test_api_errors_not_retried(code, error):
    requests = []
    def handler(request):
        requests.append(request)
        return httpx.Response(code, headers={"Location": "https://example.invalid"},
                              json={"detail": "internal diagnostic"})
    result = call("create_gpu_request", CREATE, handler)
    assert result["ok"] is False
    assert result["error"] == error
    assert result["status_code"] == code
    assert len(requests) == 1
    assert "internal diagnostic" not in json.dumps(result)


def test_timeout_has_unknown_outcome():
    requests = []
    def handler(request):
        requests.append(request)
        raise httpx.ReadTimeout("simulated timeout", request=request)
    result = call("create_gpu_request", CREATE, handler)
    assert result["ok"] is False and result["error"] == "outcome_unknown"
    assert len(requests) == 1


def test_malformed_success_not_reported_as_success():
    result = call("create_gpu_request", CREATE,
                  lambda request: httpx.Response(201, json={"message": "unknown"}))
    assert result["ok"] is False and result["error"] == "outcome_unknown"


@pytest.fixture
def signed_employee(monkeypatch, tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    path = tmp_path / "public.pem"
    path.write_bytes(key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    monkeypatch.setenv("JWT_PUBLIC_KEY_FILE", str(path))
    monkeypatch.setenv("JWT_ISSUER", "urn:nexusai:dev")
    monkeypatch.setenv("JWT_AUDIENCE", "nexusai-api")
    now = int(time.time())
    return jwt.encode({"iss": "urn:nexusai:dev", "aud": "nexusai-api",
                       "sub": "employee-001", "iat": now, "exp": now + 300,
                       "role": "admin"}, key, algorithm="RS256", headers={"typ": "at+jwt"})


def api_handler(api):
    def handler(request):
        response = api.request(request.method, request.url.path,
                               headers={"Authorization": request.headers["Authorization"],
                                        "Content-Type": "application/json"},
                               content=request.content)
        return httpx.Response(response.status_code, content=response.content)
    return handler


def test_real_api_rejects_invalid_token(signed_employee):
    from src.api.auth_app import app
    with TestClient(app) as api:
        result = call("create_gpu_request", CREATE, api_handler(api), token="not-a-jwt")
    assert result["ok"] is False and result["status_code"] == 401


def test_real_api_rejects_employee_allocation_even_with_admin_claim(signed_employee):
    from src.api.auth_app import app
    with TestClient(app) as api:
        result = call("allocate_gpu", {"ticket_id": 999999999},
                      api_handler(api), token=signed_employee)
    assert result["ok"] is False and result["status_code"] == 403
