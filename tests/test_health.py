from fastapi.testclient import TestClient

from affidava.app import app

client = TestClient(app)

def test_health_ok():
    response = client.get('/health', headers={'X-API-KEY': 'dev-affidava-key'})
    assert response.status_code == 200
    assert response.json() == {'status': 'ok'}
