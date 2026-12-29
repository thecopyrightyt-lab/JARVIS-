from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from pydantic import BaseModel, Field

from backend import store
from backend.provider import ProviderNotConfigured, ProviderUnavailable, generate_reply

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
load_dotenv(BASE_DIR / ".env")
store.initialize()

app = FastAPI(
    title="JARVIS Core API",
    version="0.4.0",
    description="A staged, permission-aware personal assistant foundation.",
)

origins = [
    item.strip()
    for item in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:8000,http://127.0.0.1:8000",
    ).split(",")
    if item.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    language: str = Field(default="en-IN", max_length=12)


class ChatResponse(BaseModel):
    reply: str
    mode: str = "setup"


class MemorySetting(BaseModel):
    enabled: bool


class MemoryNote(BaseModel):
    note: str = Field(min_length=1, max_length=1000)


def require_session(authorization: str | None = Header(default=None)) -> str:
    """Read the session bearer token from a header, never from a URL path."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="A valid session is required.")
    token = authorization[7:].strip()
    if len(token) < 32 or len(token) > 128:
        raise HTTPException(status_code=401, detail="A valid session is required.")
    return token


@app.get("/", include_in_schema=False)
def home() -> Response:
    index_file = WEB_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("<h1>JARVIS Core</h1><p>API is running. Visit /docs.</p>")


@app.get("/health")
def health() -> dict[str, str | bool]:
    return {
        "status": "ok",
        "service": "jarvis-core",
        "ai_configured": bool(os.getenv("OPENAI_API_KEY", "").strip()),
        "ai_adapter_implemented": True,
        "session_storage": "sqlite",
    }


@app.post("/api/sessions")
def create_session() -> dict[str, str | bool]:
    return {"session_id": store.create_session(), "memory_enabled": False}


@app.get("/api/session")
def read_session(token: str = Depends(require_session)) -> dict:
    try:
        return store.get_session(token)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None


@app.patch("/api/session/memory")
def update_memory(payload: MemorySetting, token: str = Depends(require_session)) -> dict[str, bool]:
    try:
        store.set_memory(token, payload.enabled)
        return {"memory_enabled": payload.enabled}
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None


@app.post("/api/session/memory")
def save_memory(payload: MemoryNote, token: str = Depends(require_session)) -> dict[str, int]:
    try:
        return {"memory_id": store.add_memory(token, payload.note.strip())}
    except PermissionError:
        raise HTTPException(status_code=403, detail="Enable memory before saving a note.") from None
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None


@app.delete("/api/session/memory/{memory_id}")
def remove_memory(memory_id: int, token: str = Depends(require_session)) -> dict[str, bool]:
    try:
        store.delete_memory(token, memory_id)
        return {"deleted": True}
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None


@app.delete("/api/session/messages")
def clear_messages(token: str = Depends(require_session)) -> dict[str, bool]:
    try:
        store.clear_history(token)
        return {"cleared": True}
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None


@app.delete("/api/session")
def remove_session(token: str = Depends(require_session)) -> dict[str, bool]:
    try:
        store.delete_session(token)
        return {"deleted": True}
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None


@app.post("/api/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, token: str = Depends(require_session)) -> ChatResponse:
    try:
        history, memories = store.history_for_chat(token)
        reply = await generate_reply(payload.message, payload.language, history, memories)
        store.add_message(token, "user", payload.message)
        store.add_message(token, "assistant", reply)
        return ChatResponse(reply=reply, mode="live")
    except ProviderNotConfigured:
        return ChatResponse(
            reply="The JARVIS core is online, but its AI provider key has not been configured on the server yet.",
            mode="setup",
        )
    except ProviderUnavailable:
        raise HTTPException(
            status_code=502,
            detail="The AI service is temporarily unavailable. Please try again shortly.",
        ) from None
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None
