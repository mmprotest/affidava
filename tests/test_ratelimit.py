from fastapi.testclient import TestClient

from lexbox.app import app
from lexbox.core import ratelimit
from lexbox.core.config import settings

client = TestClient(app)


def test_rate_limit_exceeded():
    ratelimit.rate_limiter.configure(rate=1, burst=2)
    headers = {"X-API-KEY": settings.api_key}
    try:
        assert client.get("/health", headers=headers).status_code == 200
        assert client.get("/health", headers=headers).status_code == 200
        response = client.get("/health", headers=headers)
        assert response.status_code == 429
        assert response.json()["retry_after_ms"] >= 0
    finally:
        ratelimit.rate_limiter.configure(
            rate=settings.rate_limit_rps, burst=settings.rate_limit_burst
        )
