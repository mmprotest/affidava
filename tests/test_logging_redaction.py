"""Ensure log output scrubs obvious sensitive tokens."""

import logging

import pytest

from affidava.core import logger as logger_module


@pytest.fixture(autouse=True)
def reconfigure_logging() -> None:
    logger_module.configure_logging()


def test_email_addresses_redacted(caplog: pytest.LogCaptureFixture) -> None:
    app_logger = logger_module.get_app_logger()
    with caplog.at_level(logging.INFO):
        app_logger.info(
            "Contact alice@example.com for updates",
            extra={"customer_email": "bob@firm.test"},
        )
    output = caplog.text
    assert "alice@example.com" not in output
    assert "bob@firm.test" not in output
    assert "[redacted-email]" in output


def test_numeric_tokens_redacted(caplog: pytest.LogCaptureFixture) -> None:
    app_logger = logger_module.get_app_logger()
    with caplog.at_level(logging.INFO):
        app_logger.info("Matter reference 1234-5678-90 is pending")
    assert "1234-5678-90" not in caplog.text
    assert "[redacted-number]" in caplog.text
