from fastapi.testclient import TestClient

from backend import main
from backend.provider import ProviderNotConfigured, ProviderUnavailable

client = TestClient(main.app)


def test_health_endpoint_reports_service():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "jarvis-core"
    assert response.json()["ai_adapter_implemented"] is True


def test_chat_rejects_empty_message():
    response = client.post("/api/chat", json={"message": ""})
    assert response.status_code == 422


def test_chat_returns_setup_mode_without_provider(monkeypatch):
    async def no_provider(message, language):
        raise ProviderNotConfigured()

    monkeypatch.setattr(main, "generate_reply", no_provider)
    response = client.post("/api/chat", json={"message": "Hello"})
    assert response.status_code == 200
    assert response.json()["mode"] == "setup"
    assert "not been configured" in response.json()["reply"]


def test_chat_returns_live_provider_response(monkeypatch):
    async def fake_provider(message, language):
        assert message == "Hello Jarvis"
        assert language == "en-IN"
        return "At your service."

    monkeypatch.setattr(main, "generate_reply", fake_provider)
    response = client.post(
        "/api/chat",
        json={"message": "Hello Jarvis", "language": "en-IN"},
    )
    assert response.status_code == 200
    assert response.json() == {"reply": "At your service.", "mode": "live"}


def test_chat_hides_provider_failure_details(monkeypatch):
    async def failed_provider(message, language):
        raise ProviderUnavailable("sensitive upstream detail")

    monkeypatch.setattr(main, "generate_reply", failed_provider)
    response = client.post("/api/chat", json={"message": "Hello"})
    assert response.status_code == 502
    assert "sensitive upstream detail" not in response.text
