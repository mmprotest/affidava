from fastapi.testclient import TestClient

from affidava.app import app

client = TestClient(app)

def test_health_deprecated_but_available():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers.get("Deprecation") == "true"
