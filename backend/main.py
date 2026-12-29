from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from backend.provider import ProviderNotConfigured, ProviderUnavailable, generate_reply

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
load_dotenv(BASE_DIR / ".env")

app = FastAPI(
    title="JARVIS Core API",
    version="0.2.0",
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
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    try:
        reply = await generate_reply(payload.message, payload.language)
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
