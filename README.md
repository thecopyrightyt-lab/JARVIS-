# PROJECT JARVIS

A personal AI assistant inspired by the helpful, conversational interface of JARVIS. The project is being built in verified stages: a mobile-friendly web client, a server-side AI core, opt-in memory, secure accounts, permission-aware actions, and eventually native Android and desktop clients.

> This repository is public. Never commit API keys, passwords, tokens, personal data, or private configuration.

## Current implementation

- Responsive, dark holographic web interface designed to work on mobile screens.
- FastAPI backend with health and chat endpoints.
- Server-side OpenAI chat-completions adapter. The provider is active only when `OPENAI_API_KEY` is configured privately on the server.
- Email/password registration and login with salted PBKDF2 password hashing.\n- Server-issued HttpOnly session cookies; only session-token hashes are stored in SQLite.\n- Google OpenID Connect sign-in routes, pending private OAuth credentials and callback configuration.\n- Account-linked conversations and opt-in memory, with account isolation tests.
- Bounded recent conversation history.
- Explicitly opt-in memory notes with inspect, disable, and delete controls.
- Browser speech recognition and speech synthesis where supported and permitted by the browser.
- API tests and a GitHub Actions test workflow.

## Important release status

**This is a development prototype, not a deployed public product.** There is currently no production app URL or Android APK. Do not use it for sensitive information or unattended actions.

The prototype session credential is stored in browser local storage and sent in an Authorization header. This reduces URL leakage but is not a substitute for real account authentication. There is no account login, robust per-user identity, production-grade authorization, distributed rate limiting, usage budget, or production database setup yet. A public deployment with a paid provider key would be vulnerable to abuse. Do not add a real API key to this public repository or deploy the current prototype as a public paid-API service.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your API key to .env locally. Never upload .env.
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Health: `/health`. API documentation: `/docs`.

## AI provider configuration

Set `OPENAI_API_KEY` as a server-side environment variable. Optionally set `OPENAI_MODEL` (defaults to `gpt-4o-mini`). Do not put the key in browser JavaScript, HTML, GitHub Actions logs, or a public issue. The browser sends chat messages only to the JARVIS backend.

## Privacy and safety

- Memory is off by default. Notes are saved only after the user enables memory and explicitly submits a note.
- Disabling memory clears saved notes for that session.
- Signed-in users can inspect and delete their current account session data from the interface. Account-wide deletion and export are not yet implemented.
- External side effects are not implemented. Future actions must use explicit, scoped permission and confirmation.
- Browser speech features depend on browser support and user permission; no always-on microphone is implemented.

## Roadmap

See [ROADMAP.md](ROADMAP.md) for release gates. Milestones are marked complete only after implementation and tests are verified.

## JARVIS character experience (in progress)

- The interface now includes a male/female character selector and remembers the choice on that device.
- Character presentation has idle, thinking, speaking, and empathy-style visual states; speech synthesis drives the speaking state.
- Add the original user-approved character artwork at `web/assets/jarvis-male.png` and `web/assets/jarvis-female.png`. Until those exact image files are added, the interface displays a designed fallback rather than substituting unrelated artwork.
- Current CSS motion is a lightweight visual effect, not true facial performance capture: accurate phoneme-level lip-sync, independent eye blinking, hair physics, and expressive facial animation still require rigged/segmented character assets or a suitable real-time avatar animation pipeline.
- The assistant can respond empathetically through its language and context, but it does not experience human emotions or consciousness.
