import pytest
from fastapi.testclient import TestClient
from backend import main, store
from backend.provider import ProviderNotConfigured, ProviderUnavailable

client=TestClient(main.app)

@pytest.fixture(autouse=True)
def isolated_database(tmp_path,monkeypatch):
 monkeypatch.setenv("JARVIS_DB_PATH",str(tmp_path/"jarvis-test.sqlite3")); store.initialize()

def new_session(email="user@example.com"):
 response=client.post("/api/auth/register",json={"email":email,"password":"CorrectHorseBatteryStaple!23"})
 assert response.status_code==200,response.text
 return response.cookies.get("jarvis_session")

def auth(token): return {"Authorization":"Bearer "+token}

def test_health_reports_authentication():
 data=client.get("/health").json()
 assert data["status"]=="ok" and data["authentication"]=="email_password_and_google"

def test_private_endpoints_require_authentication():
 assert client.get("/api/session").status_code==401
 assert client.post("/api/chat",json={"message":"Hello"}).status_code==401

def test_registration_rejects_weak_password_and_duplicate_email():
 assert client.post("/api/auth/register",json={"email":"weak@example.com","password":"short"}).status_code==422
 new_session()
 assert client.post("/api/auth/register",json={"email":"USER@example.com","password":"CorrectHorseBatteryStaple!23"}).status_code==409

def test_login_and_logout():
 token=new_session("login@example.com")
 client.post("/api/auth/logout",headers=auth(token))
 assert client.get("/api/session",headers=auth(token)).status_code==401
 response=client.post("/api/auth/login",json={"email":"login@example.com","password":"CorrectHorseBatteryStaple!23"})
 assert response.status_code==200 and response.cookies.get("jarvis_session")

def test_login_does_not_disclose_whether_email_exists():
 response=client.post("/api/auth/login",json={"email":"nobody@example.com","password":"WrongPassword!234"})
 assert response.status_code==401 and response.json()["detail"]=="Email or password is incorrect."

def test_chat_rejects_empty_message():
 assert client.post("/api/chat",headers=auth(new_session()),json={"message":""}).status_code==422

def test_chat_requires_valid_session():
 assert client.post("/api/chat",headers=auth("x"*40),json={"message":"Hello"}).status_code==401

def test_chat_returns_setup_mode_without_provider(monkeypatch):
 async def no_provider(message,language,history,memories): raise ProviderNotConfigured()
 monkeypatch.setattr(main,"generate_reply",no_provider)
 response=client.post("/api/chat",headers=auth(new_session()),json={"message":"Hello"})
 assert response.status_code==200 and response.json()["mode"]=="setup"
 assert "not been configured" in response.json()["reply"]

def test_chat_saves_history_and_uses_it(monkeypatch):
 seen={}
 async def fake_provider(message,language,history,memories):
  seen["history"]=history; seen["memories"]=memories; return "At your service."
 monkeypatch.setattr(main,"generate_reply",fake_provider)
 token=new_session(); headers=auth(token)
 assert client.post("/api/chat",headers=headers,json={"message":"Hello Jarvis","language":"en-IN"}).json()["reply"]=="At your service."
 client.post("/api/chat",headers=headers,json={"message":"What did I just say?"})
 assert seen["history"][-2]["content"]=="Hello Jarvis" and seen["history"][-1]["content"]=="At your service."

def test_memory_is_opt_in_and_user_controlled():
 token=new_session(); headers=auth(token)
 assert client.post("/api/session/memory",headers=headers,json={"note":"Likes concise answers"}).status_code==403
 assert client.patch("/api/session/memory",headers=headers,json={"enabled":True}).json()["memory_enabled"] is True
 memory_id=client.post("/api/session/memory",headers=headers,json={"note":"Likes concise answers"}).json()["memory_id"]
 assert client.get("/api/session",headers=headers).json()["memories"][0]["note"]=="Likes concise answers"
 client.delete(f"/api/session/memory/{memory_id}",headers=headers)
 assert client.get("/api/session",headers=headers).json()["memories"]==[]
 client.patch("/api/session/memory",headers=headers,json={"enabled":False})
 assert client.get("/api/session",headers=headers).json()["memories"]==[]

def test_accounts_cannot_read_each_others_sessions():
 first=new_session("first@example.com")
 second=new_session("second@example.com")
 store.add_message(first,"user","private to first")
 assert client.get("/api/session",headers=auth(second)).json()["messages"]==[]
 assert client.get("/api/session",headers=auth(first)).json()["messages"][0]["content"]=="private to first"

def test_deleting_session_deletes_its_data():
 token=new_session()
 assert client.delete("/api/session",headers=auth(token)).json()["deleted"] is True
 assert client.get("/api/session",headers=auth(token)).status_code==401

def test_chat_hides_provider_failure_details(monkeypatch):
 async def failed_provider(message,language,history,memories): raise ProviderUnavailable("sensitive upstream detail")
 monkeypatch.setattr(main,"generate_reply",failed_provider)
 response=client.post("/api/chat",headers=auth(new_session()),json={"message":"Hello"})
 assert response.status_code==502 and "sensitive upstream detail" not in response.text

def test_clear_history_keeps_session_and_memory():
 token=new_session(); headers=auth(token); store.add_message(token,"user","temporary chat")
 assert client.delete("/api/session/messages",headers=headers).status_code==200
 assert client.get("/api/session",headers=headers).json()["messages"]==[]
