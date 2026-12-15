import time

import jwt
import pytest

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from fastapi.testclient import TestClient

from src.api.auth_app import app


client = TestClient(app)


@pytest.fixture
def make_token(monkeypatch, tmp_path):

    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )

    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

    path = tmp_path / "public.pem"
    path.write_bytes(public_key)

    monkeypatch.setenv(
        "JWT_PUBLIC_KEY_FILE", str(path)
    )

    monkeypatch.setenv(
        "JWT_ISSUER", "urn:nexusai:dev"
    )

    monkeypatch.setenv(
        "JWT_AUDIENCE", "nexusai-api"
    )

    def create(subject="employee-001", **overrides):

        now = int(time.time())

        claims = {
            "iss": "urn:nexusai:dev",
            "aud": "nexusai-api",
            "sub": subject,
            "iat": now,
            "exp": now + 300
        }

        claims.update(overrides)

        return jwt.encode(
            claims,
            private_key,
            algorithm="RS256",
            headers={"typ": "at+jwt"}
        )

    return create


def headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_missing_token():
    assert client.get("/auth/me").status_code == 401


def test_valid_employee(make_token):

    response = client.get(
        "/auth/me",
        headers=headers(make_token())
    )

    assert response.status_code == 200
    assert response.json()["employee_id"] == "E001"


def test_expired_token(make_token):

    token = make_token(exp=int(time.time()) - 60)

    assert client.get(
        "/auth/me",
        headers=headers(token)
    ).status_code == 401


def test_invalid_issuer(make_token):

    token = make_token(iss="untrusted-issuer")

    assert client.get(
        "/auth/me",
        headers=headers(token)
    ).status_code == 401


def test_invalid_audience(make_token):

    token = make_token(aud="another-service")

    assert client.get(
        "/auth/me",
        headers=headers(token)
    ).status_code == 401


def test_unknown_identity(make_token):

    token = make_token("unknown-user")

    assert client.get(
        "/auth/me",
        headers=headers(token)
    ).status_code == 401


def test_invalid_signature(make_token):

    token = make_token()

    other_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )

    forged = jwt.encode(
        jwt.decode(
            token,
            options={"verify_signature": False}
        ),
        other_key,
        algorithm="RS256",
        headers={"typ": "at+jwt"}
    )

    assert client.get(
        "/auth/me",
        headers=headers(forged)
    ).status_code == 401


def test_employee_admin_denied(make_token):

    assert client.get(
        "/auth/admin/check",
        headers=headers(make_token())
    ).status_code == 403


def test_admin_allowed(make_token):

    assert client.get(
        "/auth/admin/check",
        headers=headers(make_token("admin-004"))
    ).status_code == 200


def test_role_escalation_denied(make_token):

    token = make_token(role="admin")

    assert client.get(
        "/auth/admin/check",
        headers=headers(token)
    ).status_code == 403


def test_manager_same_department(make_token):

    assert client.get(
        "/auth/employees/E001",
        headers=headers(make_token("manager-002"))
    ).status_code == 200


def test_manager_cross_department_denied(make_token):

    assert client.get(
        "/auth/employees/E003",
        headers=headers(make_token("manager-002"))
    ).status_code == 404


def test_employee_other_profile_denied(make_token):

    assert client.get(
        "/auth/employees/E002",
        headers=headers(make_token())
    ).status_code == 404


def test_employee_own_profile(make_token):

    assert client.get(
        "/auth/employees/E001",
        headers=headers(make_token())
    ).status_code == 200
