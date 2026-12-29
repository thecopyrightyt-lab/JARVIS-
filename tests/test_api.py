import pytest
from fastapi.testclient import TestClient

from backend import main, store
from backend.provider import ProviderNotConfigured, ProviderUnavailable

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DB_PATH", str(tmp_path / "jarvis-test.sqlite3"))
    store.initialize()


def new_session():
    response = client.post("/api/sessions")
    assert response.status_code == 200
    return response.json()["session_id"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint_reports_service():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "jarvis-core"
    assert response.json()["session_storage"] == "sqlite"


def test_private_endpoints_require_authorization_header():
    assert client.get("/api/session").status_code == 401
    assert client.post("/api/chat", json={"message": "Hello"}).status_code == 401


def test_chat_rejects_empty_message():
    response = client.post("/api/chat", headers=auth(new_session()), json={"message": ""})
    assert response.status_code == 422


def test_chat_requires_valid_session():
    response = client.post("/api/chat", headers=auth("x" * 40), json={"message": "Hello"})
    assert response.status_code == 404


def test_chat_returns_setup_mode_without_provider(monkeypatch):
    async def no_provider(message, language, history, memories):
        raise ProviderNotConfigured()

    monkeypatch.setattr(main, "generate_reply", no_provider)
    response = client.post("/api/chat", headers=auth(new_session()), json={"message": "Hello"})
    assert response.status_code == 200
    assert response.json()["mode"] == "setup"
    assert "not been configured" in response.json()["reply"]


def test_chat_saves_history_and_uses_it(monkeypatch):
    seen = {}

    async def fake_provider(message, language, history, memories):
        seen["history"] = history
        seen["memories"] = memories
        return "At your service."

    monkeypatch.setattr(main, "generate_reply", fake_provider)
    token = new_session()
    headers = auth(token)
    body = {"message": "Hello Jarvis", "language": "en-IN"}
    assert client.post("/api/chat", headers=headers, json=body).json()["reply"] == "At your service."
    body["message"] = "What did I just say?"
    client.post("/api/chat", headers=headers, json=body)
    assert seen["history"][-2]["content"] == "Hello Jarvis"
    assert seen["history"][-1]["content"] == "At your service."


def test_memory_is_opt_in_and_user_controlled():
    token = new_session()
    headers = auth(token)
    assert client.post("/api/session/memory", headers=headers, json={"note": "Likes concise answers"}).status_code == 403
    assert client.patch("/api/session/memory", headers=headers, json={"enabled": True}).json()["memory_enabled"] is True
    memory_id = client.post("/api/session/memory", headers=headers, json={"note": "Likes concise answers"}).json()["memory_id"]
    session = client.get("/api/session", headers=headers).json()
    assert session["memory_enabled"] is True
    assert session["memories"][0]["note"] == "Likes concise answers"
    client.delete(f"/api/session/memory/{memory_id}", headers=headers)
    assert client.get("/api/session", headers=headers).json()["memories"] == []
    client.patch("/api/session/memory", headers=headers, json={"enabled": False})
    assert client.get("/api/session", headers=headers).json()["memories"] == []


def test_deleting_session_deletes_its_data():
    token = new_session()
    assert client.delete("/api/session", headers=auth(token)).json()["deleted"] is True
    assert client.get("/api/session", headers=auth(token)).status_code == 404


def test_chat_hides_provider_failure_details(monkeypatch):
    async def failed_provider(message, language, history, memories):
        raise ProviderUnavailable("sensitive upstream detail")

    monkeypatch.setattr(main, "generate_reply", failed_provider)
    response = client.post("/api/chat", headers=auth(new_session()), json={"message": "Hello"})
    assert response.status_code == 502
    assert "sensitive upstream detail" not in response.text


def test_clear_history_keeps_session_and_memory():
    token = new_session()
    headers = auth(token)
    store.add_message(token, "user", "temporary chat")
    response = client.delete("/api/session/messages", headers=headers)
    assert response.status_code == 200
    data = client.get("/api/session", headers=headers).json()
    assert data["messages"] == []
