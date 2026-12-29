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


def test_health_endpoint_reports_service():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "jarvis-core"
    assert response.json()["session_storage"] == "sqlite"


def test_chat_rejects_empty_message():
    response = client.post("/api/chat", json={"message": "", "session_id": "x" * 40})
    assert response.status_code == 422


def test_chat_requires_valid_session():
    response = client.post("/api/chat", json={"message": "Hello", "session_id": "x" * 40})
    assert response.status_code == 404


def test_chat_returns_setup_mode_without_provider(monkeypatch):
    async def no_provider(message, language, history, memories):
        raise ProviderNotConfigured()

    monkeypatch.setattr(main, "generate_reply", no_provider)
    response = client.post("/api/chat", json={"message": "Hello", "session_id": new_session()})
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
    session_id = new_session()
    body = {"message": "Hello Jarvis", "language": "en-IN", "session_id": session_id}
    assert client.post("/api/chat", json=body).json()["reply"] == "At your service."
    body["message"] = "What did I just say?"
    client.post("/api/chat", json=body)
    assert seen["history"][-2]["content"] == "Hello Jarvis"
    assert seen["history"][-1]["content"] == "At your service."


def test_memory_is_opt_in_and_user_controlled():
    session_id = new_session()
    note_url = f"/api/sessions/{session_id}/memory"
    assert client.post(note_url, json={"note": "Likes concise answers"}).status_code == 403
    assert client.patch(note_url, json={"enabled": True}).json()["memory_enabled"] is True
    memory_id = client.post(note_url, json={"note": "Likes concise answers"}).json()["memory_id"]
    session = client.get(f"/api/sessions/{session_id}").json()
    assert session["memory_enabled"] is True
    assert session["memories"][0]["note"] == "Likes concise answers"
    client.delete(f"{note_url}/{memory_id}")
    assert client.get(f"/api/sessions/{session_id}").json()["memories"] == []
    client.patch(note_url, json={"enabled": False})
    assert client.get(f"/api/sessions/{session_id}").json()["memories"] == []


def test_deleting_session_deletes_its_data():
    session_id = new_session()
    assert client.delete(f"/api/sessions/{session_id}").json()["deleted"] is True
    assert client.get(f"/api/sessions/{session_id}").status_code == 404


def test_chat_hides_provider_failure_details(monkeypatch):
    async def failed_provider(message, language, history, memories):
        raise ProviderUnavailable("sensitive upstream detail")

    monkeypatch.setattr(main, "generate_reply", failed_provider)
    response = client.post("/api/chat", json={"message": "Hello", "session_id": new_session()})
    assert response.status_code == 502
    assert "sensitive upstream detail" not in response.text


def test_clear_history_keeps_session_and_memory():
    session_id = new_session()
    store.add_message(session_id, "user", "temporary chat")
    response = client.delete(f"/api/sessions/{session_id}/messages")
    assert response.status_code == 200
    data = client.get(f"/api/sessions/{session_id}").json()
    assert data["messages"] == []
