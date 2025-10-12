from fastapi.testclient import TestClient

from affidava.app import app
from affidava.core.config import settings
from affidava.core import runtime

client = TestClient(app)


def auth_headers() -> dict[str, str]:
    return {"X-API-KEY": settings.api_key}


def test_switch_prompt_updates_runtime(monkeypatch, tmp_path):
    runtime_file = tmp_path / "prompt_state"
    monkeypatch.setattr(runtime, "get_runtime_prompt_path", lambda: runtime_file)
    response = client.post(
        "/admin/switch-prompt",
        json={"name": "legal_drafting.v2"},
        headers=auth_headers(),
    )
    assert response.status_code == 200
    prompt = client.get("/admin/prompt", headers=auth_headers()).json()
    assert prompt["name"].startswith("legal_drafting.v2")
    assert runtime_file.read_text().strip() == "legal_drafting.v2"


def test_switch_model_updates_runtime(monkeypatch, tmp_path):
    runtime_file = tmp_path / "model_state.json"
    monkeypatch.setattr(runtime, "get_runtime_model_path", lambda: runtime_file)
    response = client.post(
        "/admin/switch-model",
        json={"provider": "ollama", "model": "llama3:test"},
        headers=auth_headers(),
    )
    assert response.status_code == 200
    model = client.get("/admin/model", headers=auth_headers()).json()
    assert model["model"] == "llama3:test"
    assert model["provider"] == "ollama"
    assert "ollama" in runtime_file.read_text()
