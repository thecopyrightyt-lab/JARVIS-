from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from backend import store
from backend.provider import ProviderNotConfigured, ProviderUnavailable, generate_reply

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
load_dotenv(BASE_DIR / ".env")
store.initialize()

app = FastAPI(
    title="JARVIS Core API",
    version="0.3.0",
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
    session_id: str = Field(min_length=32, max_length=128)


class ChatResponse(BaseModel):
    reply: str
    mode: str = "setup"


class MemorySetting(BaseModel):
    enabled: bool


class MemoryNote(BaseModel):
    note: str = Field(min_length=1, max_length=1000)


@app.get("/", include_in_schema=False)
def home() -> FileResponse | HTMLResponse:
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


@app.get("/api/sessions/{session_id}")
def read_session(session_id: str) -> dict:
    try:
        return store.get_session(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None


@app.patch("/api/sessions/{session_id}/memory")
def update_memory(session_id: str, payload: MemorySetting) -> dict[str, bool]:
    try:
        store.set_memory(session_id, payload.enabled)
        return {"memory_enabled": payload.enabled}
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None


@app.post("/api/sessions/{session_id}/memory")
def save_memory(session_id: str, payload: MemoryNote) -> dict[str, int]:
    try:
        return {"memory_id": store.add_memory(session_id, payload.note.strip())}
    except PermissionError:
        raise HTTPException(status_code=403, detail="Enable memory before saving a note.") from None
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None


@app.delete("/api/sessions/{session_id}/memory/{memory_id}")
def remove_memory(session_id: str, memory_id: int) -> dict[str, bool]:
    try:
        store.delete_memory(session_id, memory_id)
        return {"deleted": True}
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None


@app.delete("/api/sessions/{session_id}/messages")\ndef clear_messages(session_id: str) -> dict[str, bool]:\n    try:\n        store.clear_history(session_id)\n        return {"cleared": True}\n    except KeyError:\n        raise HTTPException(status_code=404, detail="Session not found.") from None\n\n\n@app.delete("/api/sessions/{session_id}")
def remove_session(session_id: str) -> dict[str, bool]:
    try:
        store.delete_session(session_id)
        return {"deleted": True}
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found.") from None


@app.post("/api/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    try:
        history, memories = store.history_for_chat(payload.session_id)
        reply = await generate_reply(payload.message, payload.language, history, memories)
        store.add_message(payload.session_id, "user", payload.message)
        store.add_message(payload.session_id, "assistant", reply)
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
