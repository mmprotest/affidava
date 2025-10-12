"""Tests for OIDC validator and dependency."""

from __future__ import annotations

import base64
import json
import time
from typing import Any

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from affidava.auth import UserContext, require_user
from affidava.auth import deps as auth_deps
from affidava.auth.oidc import OIDCValidator
from affidava.config import settings


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _int_to_bytes(value: int) -> bytes:
    length = max(1, (value.bit_length() + 7) // 8)
    return value.to_bytes(length, "big")


def _generate_keys() -> tuple[rsa.RSAPrivateKey, dict[str, Any]]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_numbers = private_key.public_key().public_numbers()
    jwk = {
        "kty": "RSA",
        "kid": "test",
        "use": "sig",
        "alg": "RS256",
        "n": _b64url(_int_to_bytes(public_numbers.n)),
        "e": _b64url(_int_to_bytes(public_numbers.e)),
    }
    return private_key, {"keys": [jwk]}


def _encode_segment(data: dict[str, Any]) -> str:
    return _b64url(json.dumps(data, separators=(",", ":")).encode())


def _encode_jwt(header: dict[str, Any], payload: dict[str, Any], private_key: rsa.RSAPrivateKey) -> str:
    header_segment = _encode_segment(header)
    payload_segment = _encode_segment(payload)
    signing_input = f"{header_segment}.{payload_segment}".encode()
    signature = private_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    signature_segment = _b64url(signature)
    return "".join([header_segment, ".", payload_segment, ".", signature_segment])


def _build_validator(
    monkeypatch: pytest.MonkeyPatch,
    allowed_groups: list[str],
    role_map: dict[str, str],
) -> tuple[OIDCValidator, rsa.RSAPrivateKey]:
    private_key, jwks = _generate_keys()
    validator = OIDCValidator(
        issuer="https://login.example.com/tenant/v2.0",
        audience="api://affidava",
        jwks_url="https://login.example.com/keys",
        allowed_groups=allowed_groups,
        role_map=role_map,
    )

    async def fake_load() -> dict[str, Any]:
        return jwks

    monkeypatch.setattr(validator, "_load_jwks", fake_load)

    async def fake_get_validator() -> OIDCValidator:
        return validator

    monkeypatch.setattr(auth_deps, "get_validator", fake_get_validator)
    monkeypatch.setattr(settings, "auth_mode", "oidc")
    return validator, private_key


def _issue_token(
    validator: OIDCValidator,
    private_key: rsa.RSAPrivateKey,
    groups: list[str],
    roles: list[str] | None = None,
) -> str:
    header = {"alg": "RS256", "typ": "JWT", "kid": "test"}
    payload: dict[str, Any] = {
        "iss": validator.issuer,
        "aud": validator.audience,
        "sub": "user-123",
        "email": "user@example.com",
        "name": "Example User",
        "groups": groups,
        "exp": int(time.time()) + 3600,
    }
    if roles:
        payload["roles"] = roles
    return _encode_jwt(header, payload, private_key)


def _build_app(required_role: str | None = None) -> FastAPI:
    app = FastAPI()
    @app.get("/protected")
    async def protected(
        user: UserContext = Depends(require_user(required_role))  # noqa: B008
    ) -> dict[str, Any]:
        return {"subject": user.subject, "roles": sorted(user.roles)}

    return app


def test_oidc_validation_success(monkeypatch: pytest.MonkeyPatch) -> None:
    validator, private_key = _build_validator(
        monkeypatch,
        allowed_groups=["Affidava-Admins", "Affidava-Users"],
        role_map={"Affidava-Admins": "admin"},
    )
    token = _issue_token(validator, private_key, groups=["Affidava-Admins"])

    app = _build_app(required_role="admin")
    client = TestClient(app)
    response = client.get("/protected", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["subject"] == "user-123"
    assert "admin" in body["roles"]
    assert "user" in body["roles"]  # inherited role


def test_oidc_forbidden_role(monkeypatch: pytest.MonkeyPatch) -> None:
    validator, private_key = _build_validator(
        monkeypatch,
        allowed_groups=["Affidava-Users"],
        role_map={"Affidava-Users": "user"},
    )
    token = _issue_token(validator, private_key, groups=["Affidava-Users"])

    app = _build_app(required_role="admin")
    client = TestClient(app)
    response = client.get("/protected", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403


def test_oidc_missing_token(monkeypatch: pytest.MonkeyPatch) -> None:
    _build_validator(
        monkeypatch,
        allowed_groups=["Affidava-Admins"],
        role_map={"Affidava-Admins": "admin"},
    )
    app = _build_app(required_role="admin")
    client = TestClient(app)
    response = client.get("/protected")
    assert response.status_code == 401


def test_oidc_disallowed_group(monkeypatch: pytest.MonkeyPatch) -> None:
    validator, private_key = _build_validator(
        monkeypatch,
        allowed_groups=["Affidava-Admins"],
        role_map={"Affidava-Admins": "admin"},
    )
    token = _issue_token(validator, private_key, groups=["Other-Group"])
    app = _build_app(required_role="admin")
    client = TestClient(app)
    response = client.get("/protected", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
