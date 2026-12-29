# PROJECT JARVIS

A personal AI assistant project inspired by the helpful, conversational interface of JARVIS. The goal is to build this in verified stages: voice interaction, a secure AI core, opt-in memory, a permission-aware task planner, and later Android/desktop integrations.

> This repository is public. Never commit API keys, passwords, tokens, personal data, or private configuration.

## Current status

This is the project foundation, not a finished autonomous assistant. The current milestone is a minimal FastAPI service with a health endpoint and a safe placeholder chat route. A configured provider key does not mean a working AI integration.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/health for the service health check and http://127.0.0.1:8000/docs for API documentation.

## Configuration

Copy `.env.example` to `.env` for local configuration. Keep `.env` private and untracked. Do not add real credentials to GitHub, even temporarily.

## Safety principles

- Start with read-only and low-risk capabilities.
- Require explicit confirmation before external side effects (messages, purchases, account changes, device actions).
- Keep provider credentials server-side only.
- Add authentication, rate limits, strict CORS, audit logs, and secret redaction before exposing the API publicly.
- Make memory opt-in, inspectable, exportable, and deletable.
- Never claim a task succeeded until the connected service confirms it.

## Roadmap

See [ROADMAP.md](ROADMAP.md). Milestones are marked complete only after implementation and tests are verified.
