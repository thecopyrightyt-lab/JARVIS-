# PROJECT JARVIS

A personal AI assistant project inspired by the helpful, conversational interface of JARVIS. The goal is to build this in verified stages: voice interaction, a secure AI core, opt-in memory, a permission-aware task planner, and later Android/desktop integrations.

> This repository is public. Never commit API keys, passwords, tokens, personal data, or private configuration.

## Current status

The project includes a responsive browser interface, a FastAPI service, and a server-side OpenAI chat-completions adapter. The adapter becomes live only after an API key is configured privately in the server environment. No credential belongs in this repository.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your API key to .env locally. Never upload .env.
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Health: /health. API documentation: /docs.

## AI provider configuration

Set OPENAI_API_KEY as a server-side environment variable. Optionally set OPENAI_MODEL (defaults to gpt-4o-mini). Do not put the key in browser JavaScript, HTML, GitHub Actions logs, or a public issue. The browser sends chat messages only to the JARVIS backend.

## Safety and limitations

- The provider adapter has a request timeout and does not expose upstream error details.
- The current chat request is stateless; conversation history and persistent memory are not implemented yet.
- There is no authentication or per-user isolation yet. Do not deploy this endpoint publicly with a real key until authentication, rate limits, abuse controls, and usage budgets are added.
- Browser speech recognition and synthesis depend on browser support and user permission.
- No background microphone listening or device control is implemented.
- External side effects must require explicit user confirmation.

## Roadmap

See [ROADMAP.md](ROADMAP.md). Mark milestones complete only after implementation and tests are verified.
