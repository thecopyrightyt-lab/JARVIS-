# JARVIS Architecture — Initial Foundation

## Current request flow

1. The browser loads the static interface from the FastAPI root route.
2. The interface checks GET /health to display core availability.
3. The user submits a message to POST /api/chat.
4. FastAPI validates the request with Pydantic.
5. The current handler returns an honest setup-mode placeholder.

## Current components

- `web/index.html`: responsive client interface, browser speech recognition, and speech synthesis.
- `backend/main.py`: FastAPI application, CORS configuration, health route, and chat contract.
- `tests/test_api.py`: basic API contract tests.
- `.env.example`: names of local environment variables only; no credentials.

## Planned AI adapter boundary

The future provider adapter must run only on the server. The browser must never receive provider credentials. The adapter should enforce request timeouts, bounded input/output, safe error handling, and usage limits. Provider selection and key configuration must be explicit.

## Planned autonomy boundary

A future planner may propose actions, but tools should be separated by permission scope:
- Read-only actions may run under an explicitly granted scope.
- Reversible low-risk actions may require a lightweight confirmation policy.
- External side effects (sending, buying, deleting, publishing, changing account/device settings) require explicit user confirmation.
- High-impact or unsupported actions must be refused.

Every executed action should record the requesting user, tool, permission decision, timestamp, and outcome while avoiding secrets and unnecessary personal content.

## Planned memory boundary

Memory must be opt-in and scoped to an authenticated user. Users must be able to inspect, export, and delete it. Secrets and sensitive categories must not be silently persisted.

## Deployment boundary

The current defaults are for local development. Before public deployment, configure authentication, a strict CORS allowlist, HTTPS, rate limiting, secret management, monitoring, and a security review.
