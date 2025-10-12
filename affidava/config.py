"""Centralised application configuration."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any, Literal

from pydantic import (
    AliasChoices,
    BaseModel,
    Field,
    HttpUrl,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseModel):
    """Settings controlling database access."""

    url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/affidava",
        description="SQLAlchemy connection URL",
    )


class OIDCSettings(BaseModel):
    """OIDC configuration."""

    issuer: HttpUrl | None = Field(default=None, description="OpenID provider issuer URL")
    audience: str | None = Field(default=None, description="Expected audience for JWT tokens")
    jwks_url: HttpUrl | None = Field(default=None, description="JWKS endpoint for token validation")
    allowed_groups: list[str] = Field(
        default_factory=list,
        description="Subset of IdP groups permitted to access the service",
    )
    role_map: dict[str, str] = Field(
        default_factory=dict,
        description="Mapping of IdP groups to application roles",
    )

    @field_validator("allowed_groups", mode="before")
    @classmethod
    def _split_groups(cls, value: Any) -> list[str]:
        if value in (None, ""):
            return []
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        if isinstance(value, (list, tuple)):
            return [str(item).strip() for item in value if str(item).strip()]
        raise TypeError("OIDC allowed groups must be a string or list")

    @field_validator("role_map", mode="before")
    @classmethod
    def _parse_role_map(cls, value: Any) -> dict[str, str]:
        if value in (None, ""):
            return {}
        if isinstance(value, dict):
            return {str(k): str(v) for k, v in value.items()}
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
            except json.JSONDecodeError as exc:  # pragma: no cover - defensive
                raise ValueError("OIDC_ROLE_MAP must be valid JSON") from exc
            if not isinstance(parsed, dict):
                raise ValueError("OIDC_ROLE_MAP must decode to a JSON object")
            return {str(k): str(v) for k, v in parsed.items()}
        raise TypeError("OIDC_ROLE_MAP must be a JSON object or string")


class TelemetrySettings(BaseModel):
    """Telemetry configuration covering tracing & metrics."""

    otlp_endpoint: str | None = Field(default=None, description="OTLP/gRPC collector endpoint")
    otlp_headers: dict[str, str] = Field(default_factory=dict, description="Additional OTLP headers")
    enable_tracing: bool = Field(default=False, description="Toggle OpenTelemetry tracing")
    enable_metrics: bool = Field(default=True, description="Toggle Prometheus metrics endpoint")
    service_name: str = Field(default="affidava", description="Telemetry service name")

    @field_validator("otlp_headers", mode="before")
    @classmethod
    def _parse_headers(cls, value: Any) -> dict[str, str]:
        if value in (None, ""):
            return {}
        if isinstance(value, dict):
            return {str(k): str(v) for k, v in value.items()}
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
            except json.JSONDecodeError as exc:  # pragma: no cover - defensive
                raise ValueError("TELEMETRY_OTLP_HEADERS must be valid JSON") from exc
            if not isinstance(parsed, dict):
                raise ValueError("TELEMETRY_OTLP_HEADERS must decode to a JSON object")
            return {str(k): str(v) for k, v in parsed.items()}
        raise TypeError("TELEMETRY_OTLP_HEADERS must be a JSON object or string")


class EvalSettings(BaseModel):
    """Settings for the evaluation harness thresholds."""

    min_faithfulness: float = Field(default=0.75, ge=0.0, le=1.0)
    min_retrieval_precision: float = Field(default=0.6, ge=0.0, le=1.0)


class AppSettings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=("settings_",),
    )

    environment: Literal["dev", "staging", "prod"] = Field(
        default="dev",
        validation_alias=AliasChoices("environment", "ENVIRONMENT", "APP_ENV"),
        description="Deployment environment flag controlling hardened defaults",
    )
    # Authentication & authorisation
    auth_mode: Literal["oidc", "apikey"] = Field(
        default="apikey",
        validation_alias=AliasChoices("auth_mode", "AUTH_MODE"),
    )
    api_key: str = Field(
        default="dev-affidava-key",
        validation_alias=AliasChoices("api_key", "API_KEY"),
    )

    oidc_issuer: str | None = Field(
        default=None,
        validation_alias=AliasChoices("oidc_issuer", "OIDC_ISSUER"),
    )
    oidc_audience: str | None = Field(
        default=None,
        validation_alias=AliasChoices("oidc_audience", "OIDC_AUDIENCE"),
    )
    oidc_jwks_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("oidc_jwks_url", "OIDC_JWKS_URL"),
    )
    oidc_allowed_groups: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("oidc_allowed_groups", "OIDC_ALLOWED_GROUPS"),
    )
    oidc_role_map: dict[str, str] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("oidc_role_map", "OIDC_ROLE_MAP"),
    )

    enable_admin_routes: bool | None = Field(
        default=None,
        validation_alias=AliasChoices("enable_admin_routes", "ENABLE_ADMIN_ROUTES"),
        description="Override for exposing administrative endpoints",
    )

    # Database & runtime
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/affidava",
        validation_alias=AliasChoices("database_url", "DATABASE_URL"),
    )
    log_level: str = Field(
        default="INFO",
        validation_alias=AliasChoices("log_level", "LOG_LEVEL"),
    )
    request_timeout_seconds: int = Field(
        default=30,
        ge=1,
        le=120,
        validation_alias=AliasChoices("request_timeout_seconds", "REQUEST_TIMEOUT_SECONDS"),
    )

    # LLM & embeddings
    model_provider: Literal["ollama", "openai"] = Field(
        default="ollama",
        validation_alias=AliasChoices("model_provider", "MODEL_PROVIDER"),
    )
    openai_api_key: str = Field(
        default="changeme",
        validation_alias=AliasChoices("openai_api_key", "OPENAI_API_KEY"),
    )
    openai_base_url: str = Field(
        default="https://api.openai.com/v1",
        validation_alias=AliasChoices("openai_base_url", "OPENAI_BASE_URL"),
    )
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        validation_alias=AliasChoices("ollama_base_url", "OLLAMA_BASE_URL"),
    )
    model_name: str = Field(
        default="llama3.1:8b",
        validation_alias=AliasChoices("model_name", "MODEL_NAME"),
    )
    embed_model: str = Field(
        default="all-minilm-l6-v2",
        validation_alias=AliasChoices("embed_model", "EMBED_MODEL"),
    )
    top_k: int = Field(
        default=5,
        validation_alias=AliasChoices("top_k", "TOP_K"),
    )
    temperature: float = Field(
        default=0.2,
        validation_alias=AliasChoices("temperature", "TEMPERATURE"),
    )
    max_tokens: int = Field(
        default=1024,
        validation_alias=AliasChoices("max_tokens", "MAX_TOKENS"),
    )

    # Audit & prompts
    audit_log_dir: str = Field(
        default="./.audits",
        validation_alias=AliasChoices("audit_log_dir", "AUDIT_LOG_DIR"),
    )
    prompts_dir: str = Field(
        default="./config/prompts",
        validation_alias=AliasChoices("prompts_dir", "PROMPTS_DIR"),
    )
    prompt_name: str = Field(
        default="legal_drafting.v1",
        validation_alias=AliasChoices("prompt_name", "PROMPT_NAME"),
    )

    # SSL (legacy compatibility)
    ssl_cert_path: str = Field(
        default=".certs/dev.crt",
        validation_alias=AliasChoices("ssl_cert_path", "SSL_CERT_PATH"),
    )
    ssl_key_path: str = Field(
        default=".certs/dev.key",
        validation_alias=AliasChoices("ssl_key_path", "SSL_KEY_PATH"),
    )

    # Telemetry & evaluations
    telemetry_otlp_endpoint: str | None = Field(
        default=None,
        validation_alias=AliasChoices("telemetry_otlp_endpoint", "TELEMETRY_OTLP_ENDPOINT"),
    )
    telemetry_otlp_headers: dict[str, str] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("telemetry_otlp_headers", "TELEMETRY_OTLP_HEADERS"),
    )
    telemetry_enable_tracing: bool = Field(
        default=False,
        validation_alias=AliasChoices("telemetry_enable_tracing", "TELEMETRY_ENABLE_TRACING"),
    )
    telemetry_enable_metrics: bool = Field(
        default=True,
        validation_alias=AliasChoices("telemetry_enable_metrics", "TELEMETRY_ENABLE_METRICS"),
    )
    telemetry_service_name: str = Field(
        default="affidava",
        validation_alias=AliasChoices("telemetry_service_name", "TELEMETRY_SERVICE_NAME"),
    )
    eval_min_faithfulness: float = Field(
        default=0.75,
        ge=0.0,
        le=1.0,
        validation_alias=AliasChoices("eval_min_faithfulness", "EVAL_MIN_FAITHFULNESS"),
    )
    eval_min_retrieval_precision: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        validation_alias=AliasChoices("eval_min_retrieval_precision", "EVAL_MIN_RETRIEVAL_PRECISION"),
    )

    rate_limit_rps: float = Field(
        default=3.0,
        validation_alias=AliasChoices("rate_limit_rps", "RATE_LIMIT_RPS"),
    )
    rate_limit_burst: int = Field(
        default=6,
        validation_alias=AliasChoices("rate_limit_burst", "RATE_LIMIT_BURST"),
    )

    @field_validator("telemetry_otlp_headers", mode="before")
    @classmethod
    def _parse_otlp_headers(cls, value: Any) -> dict[str, str]:
        return TelemetrySettings._parse_headers(value)

    @field_validator("oidc_allowed_groups", mode="before")
    @classmethod
    def _preprocess_groups(cls, value: Any) -> list[str]:
        return OIDCSettings._split_groups(value)

    @field_validator("oidc_role_map", mode="before")
    @classmethod
    def _preprocess_role_map(cls, value: Any) -> dict[str, str]:
        return OIDCSettings._parse_role_map(value)

    def database(self) -> DatabaseSettings:
        """Return database configuration."""
        return DatabaseSettings(url=self.database_url)

    def oidc(self) -> OIDCSettings:
        """Return OpenID Connect configuration."""
        return OIDCSettings(
            issuer=self.oidc_issuer,
            audience=self.oidc_audience,
            jwks_url=self.oidc_jwks_url,
            allowed_groups=self.oidc_allowed_groups,
            role_map=self.oidc_role_map,
        )

    def telemetry(self) -> TelemetrySettings:
        """Return telemetry configuration."""
        return TelemetrySettings(
            otlp_endpoint=self.telemetry_otlp_endpoint,
            otlp_headers=self.telemetry_otlp_headers,
            enable_tracing=self.telemetry_enable_tracing,
            enable_metrics=self.telemetry_enable_metrics,
            service_name=self.telemetry_service_name,
        )

    def evaluations(self) -> EvalSettings:
        """Return evaluation threshold configuration."""
        return EvalSettings(
            min_faithfulness=self.eval_min_faithfulness,
            min_retrieval_precision=self.eval_min_retrieval_precision,
        )

    def admin_routes_enabled(self) -> bool:
        """Return whether admin routes should be exposed."""
        if self.enable_admin_routes is not None:
            return self.enable_admin_routes
        return self.environment != "prod"

    def redacted(self) -> dict[str, Any]:
        """Return a redacted view suitable for logging."""
        sensitive_fields = {
            "api_key",
            "openai_api_key",
            "database_url",
        }
        output: dict[str, Any] = {}
        for key, value in self.model_dump().items():
            if key in sensitive_fields and value:
                output[key] = "***"
            else:
                output[key] = value
        return output

    @model_validator(mode="after")
    def _validate_security_controls(self) -> "AppSettings":
        """Enforce hardened defaults for sensitive environments."""
        if self.environment == "prod" and self.auth_mode != "oidc":
            raise ValueError("AUTH_MODE must be 'oidc' when ENVIRONMENT=prod")
        return self


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """Return cached settings instance."""
    try:
        return AppSettings()
    except ValidationError as exc:  # pragma: no cover - startup validation
        raise RuntimeError("Invalid configuration") from exc


settings = get_settings()
