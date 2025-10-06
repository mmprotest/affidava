from fastapi.testclient import TestClient

from lexbox.app import app

client = TestClient(app)

def test_health_ok():
    response = client.get('/health', headers={'X-API-KEY': 'dev-lexbox-key'})
    assert response.status_code == 200
    assert response.json() == {'status': 'ok'}
