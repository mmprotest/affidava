from fastapi.testclient import TestClient

from affidava.app import app

client = TestClient(app)

def test_health_requires_api_key():
    response = client.get('/health')
    assert response.status_code == 401
