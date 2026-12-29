from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"

app = FastAPI(
    title="JARVIS Core API",
    version="0.1.0",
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
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    language: str = Field(default="en-IN", max_length=12)


class ChatResponse(BaseModel):
    reply: str
    mode: str = "setup"


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    index_file = WEB_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    # Keep the API usable before the web client is added.
    from fastapi.responses import HTMLResponse
    return HTMLResponse("<h1>JARVIS Core</h1><p>API is running. Visit /docs.</p>")


@app.get("/health")
def health() -> dict[str, str | bool]:
    return {
        "status": "ok",
        "service": "jarvis-core",
        "ai_configured": bool(os.getenv("OPENAI_API_KEY")),
        "ai_adapter_implemented": False,
    }


@app.post("/api/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    # A real provider adapter will be added only with server-side key handling,
    # timeouts, error handling, and tests. A key by itself is not an integration.
    return ChatResponse(
        reply=(
            "I received your message. The JARVIS API is running, "
            "but live AI responses are not connected yet."
        ),
        mode="setup",
    )
