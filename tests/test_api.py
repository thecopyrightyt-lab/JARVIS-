from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_health_endpoint_reports_service():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "jarvis-core"


def test_chat_rejects_empty_message():
    response = client.post("/api/chat", json={"message": ""})
    assert response.status_code == 422


def test_chat_returns_honest_setup_mode():
    response = client.post("/api/chat", json={"message": "Hello"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "setup"
    assert "not connected" in payload["reply"]
