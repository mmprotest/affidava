"""OIDC token validation utilities."""

from __future__ import annotations

import asyncio
import base64
import binascii
import json
import time
from dataclasses import dataclass
from typing import Any

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from fastapi import HTTPException, status

try:  # pragma: no cover - prefer Authlib when available
    from authlib.jose import JsonWebKey, jwt
    from authlib.jose.errors import JoseError

    _AUTHLIB_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover - fallback when Authlib missing
    JsonWebKey = None  # type: ignore[assignment]
    jwt = None  # type: ignore[assignment]
    JoseError = Exception  # type: ignore[assignment]
    _AUTHLIB_AVAILABLE = False

from affidava.config import settings


@dataclass(frozen=True, slots=True)
class OIDCIdentity:
    """Represents the validated OIDC identity."""

    subject: str
    email: str | None
    name: str | None
    roles: frozenset[str]
    groups: frozenset[str]
    claims: dict[str, Any]


class OIDCValidator:
    """Validate JWTs issued by an OpenID Connect provider."""

    def __init__(
        self,
        *,
        issuer: str,
        audience: str,
        jwks_url: str,
        allowed_groups: list[str],
        role_map: dict[str, str],
        cache_ttl: int = 300,
    ) -> None:
        self.issuer = issuer
        self.audience = audience
        self.jwks_url = jwks_url
        self.allowed_groups = [group.strip() for group in allowed_groups if group.strip()]
        self.role_map = {key.strip(): value.strip() for key, value in role_map.items() if key and value}
        self.cache_ttl = cache_ttl
        self._jwks: dict[str, Any] | None = None
        self._jwks_expiry: float = 0
        self._lock = asyncio.Lock()

    async def _load_jwks(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(self.jwks_url)
            response.raise_for_status()
            return response.json()

    async def _get_jwks(self) -> dict[str, Any]:
        async with self._lock:
            now = time.time()
            if self._jwks and now < self._jwks_expiry:
                return self._jwks
            jwks = await self._load_jwks()
            self._jwks = jwks
            self._jwks_expiry = now + self.cache_ttl
            return jwks

    def _extract_groups(self, claims: dict[str, Any]) -> set[str]:
        raw_groups = set()
        for key in ("groups", "roles"):
            value = claims.get(key)
            if isinstance(value, str):
                raw_groups.update({part.strip() for part in value.split(",") if part.strip()})
            elif isinstance(value, (list, tuple, set)):
                raw_groups.update({str(part).strip() for part in value if str(part).strip()})
        return raw_groups

    def _map_roles(self, claims: dict[str, Any], groups: set[str]) -> frozenset[str]:
        roles = set()
        raw_roles = claims.get("roles")
        if isinstance(raw_roles, str):
            roles.update({raw_roles.lower()})
        elif isinstance(raw_roles, (list, tuple, set)):
            roles.update({str(role).lower() for role in raw_roles})
        for group in groups:
            mapped = self.role_map.get(group)
            if mapped:
                roles.add(mapped.lower())
        if not roles and groups:
            roles.add("user")
        expanded: set[str] = set()
        for role in roles:
            expanded.add(role)
            if role == "admin":
                expanded.update({"user", "read_only"})
            elif role == "user":
                expanded.add("read_only")
        if not expanded:
            expanded.add("read_only")
        return frozenset(expanded)

    def _check_allowed_groups(self, groups: set[str]) -> None:
        if not self.allowed_groups:
            return
        if not groups.intersection(self.allowed_groups):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not in allowed group")

    async def validate(self, token: str) -> OIDCIdentity:
        """Validate a JWT and return the associated identity."""

        jwks = await self._get_jwks()
        if _AUTHLIB_AVAILABLE:
            claims_data = self._validate_with_authlib(token, jwks)
        else:
            claims_data = self._validate_with_builtin(token, jwks)
        subject = str(claims_data.get("sub"))
        if not subject:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token missing subject")
        groups = self._extract_groups(claims_data)
        self._check_allowed_groups(groups)
        roles = self._map_roles(claims_data, groups)
        email = claims_data.get("email") or claims_data.get("upn")
        name = claims_data.get("name") or claims_data.get("preferred_username")
        return OIDCIdentity(
            subject=subject,
            email=str(email) if email else None,
            name=str(name) if name else None,
            roles=roles,
            groups=frozenset(groups),
            claims=claims_data,
        )


    def _validate_with_authlib(self, token: str, jwks: dict[str, Any]) -> dict[str, Any]:
        key_set = JsonWebKey.import_key_set(jwks)
        options: dict[str, Any] = {
            "exp": {"essential": True},
            "iss": {"values": [self.issuer]},
            "aud": {"essential": True, "values": [self.audience]},
        }
        if self.issuer.endswith("/v2.0"):
            options["azp"] = {"essential": False}
        try:
            claims = jwt.decode(token, key_set, claims_options=options)
            claims.validate()
        except (JoseError, HTTPException) as exc:  # pragma: no cover - handled by Authlib
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc
        return dict(claims)

    def _validate_with_builtin(self, token: str, jwks: dict[str, Any]) -> dict[str, Any]:
        parts = token.split(".")
        if len(parts) != 3:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed token")
        header_b64, payload_b64, signature_b64 = parts
        header = self._decode_segment(header_b64)
        payload = self._decode_segment(payload_b64)
        signature = self._decode_bytes(signature_b64)
        kid = header.get("kid")
        key_data = self._select_jwk(jwks, kid)
        public_key = self._jwk_to_public_key(key_data)
        message = f"{header_b64}.{payload_b64}".encode()
        try:
            public_key.verify(signature, message, padding.PKCS1v15(), hashes.SHA256())
        except InvalidSignature as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token signature") from exc
        self._validate_claims(payload)
        return payload

    def _decode_segment(self, segment: str) -> dict[str, Any]:
        try:
            data = json.loads(self._decode_bytes(segment))
        except json.JSONDecodeError as exc:  # pragma: no cover - defensive
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc
        if not isinstance(data, dict):  # pragma: no cover - defensive
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token structure")
        return data

    def _decode_bytes(self, segment: str) -> bytes:
        padding_needed = (-len(segment)) % 4
        segment_padded = segment + ("=" * padding_needed)
        try:
            return base64.urlsafe_b64decode(segment_padded.encode("ascii"))
        except (ValueError, binascii.Error) as exc:  # pragma: no cover - defensive
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token encoding") from exc

    def _select_jwk(self, jwks: dict[str, Any], kid: str | None) -> dict[str, Any]:
        keys = jwks.get("keys", [])
        for entry in keys:
            if kid is None or entry.get("kid") == kid:
                return entry
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No matching signing key")

    def _jwk_to_public_key(self, jwk_data: dict[str, Any]) -> rsa.RSAPublicKey:
        if jwk_data.get("kty") != "RSA":  # pragma: no cover - defensive
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unsupported key type")
        n = self._decode_bytes(str(jwk_data["n"]))
        e = self._decode_bytes(str(jwk_data["e"]))
        public_numbers = rsa.RSAPublicNumbers(
            e=int.from_bytes(e, "big"),
            n=int.from_bytes(n, "big"),
        )
        return public_numbers.public_key()

    def _validate_claims(self, claims: dict[str, Any]) -> None:
        issuer = claims.get("iss")
        audience = claims.get("aud")
        if issuer != self.issuer:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid issuer")
        if isinstance(audience, str):
            audiences = {audience}
        elif isinstance(audience, (list, tuple, set)):
            audiences = {str(aud) for aud in audience}
        else:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid audience")
        if self.audience not in audiences:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid audience")
        now = int(time.time())
        exp = claims.get("exp")
        if exp is None or int(exp) <= now:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
        nbf = claims.get("nbf")
        if nbf is not None and int(nbf) > now:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token not yet valid")


_validator: OIDCValidator | None = None
_validator_lock = asyncio.Lock()


async def get_validator() -> OIDCValidator:
    """Return a cached validator constructed from settings."""

    global _validator
    if _validator is not None:
        return _validator
    async with _validator_lock:
        if _validator is None:
            oidc_cfg = settings.oidc()
            if not oidc_cfg.issuer or not oidc_cfg.audience or not oidc_cfg.jwks_url:
                raise RuntimeError("OIDC is not fully configured")
            _validator = OIDCValidator(
                issuer=str(oidc_cfg.issuer),
                audience=oidc_cfg.audience,
                jwks_url=str(oidc_cfg.jwks_url),
                allowed_groups=oidc_cfg.allowed_groups,
                role_map=oidc_cfg.role_map,
            )
        return _validator

