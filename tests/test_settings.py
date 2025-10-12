"""Tests for hardened configuration defaults."""

import pytest

from affidava.config import AppSettings


def test_prod_requires_oidc() -> None:
    with pytest.raises(ValueError):
        AppSettings(environment="prod", auth_mode="apikey")


def test_admin_routes_disabled_by_default_in_prod() -> None:
    settings = AppSettings(environment="prod", auth_mode="oidc")
    assert not settings.admin_routes_enabled()


def test_admin_routes_can_be_opted_in() -> None:
    settings = AppSettings(environment="prod", auth_mode="oidc", enable_admin_routes=True)
    assert settings.admin_routes_enabled()
