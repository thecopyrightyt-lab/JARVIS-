# JARVIS Architecture — Prototype Sessions and Memory

## Current request flow
1. The browser loads the static interface from FastAPI.
2. The client creates or restores a random session capability token.
3. Messages are sent to the API with that session token.
4. The backend loads up to the last 20 conversation messages and sends them to the server-side provider adapter.
5. Successful user/assistant turns are stored in SQLite.

## Current components
- `web/index.html`: responsive client, browser speech recognition/synthesis, session restore, and memory controls.
- `backend/main.py`: FastAPI routes, request validation, CORS, session and memory endpoints.
- `backend/store.py`: SQLite persistence; only a SHA-256 hash of the session bearer token is stored.
- `backend/provider.py`: server-side model adapter with bounded conversation context and optional user-approved notes.
- `tests/test_api.py`: API, history, memory opt-in, and deletion tests.

## Session and memory behavior
- A session is created with a cryptographically random bearer token. Possession of the token grants access to that session.
- Conversation history is retained in SQLite until the user clears it or deletes the session.
- Persistent memory is off by default. Enabling it allows only explicit user-entered notes to be saved.
- Disabling memory deletes all saved notes for that session. Individual notes can also be deleted.
- Deleting a session cascades to its messages and memory notes.
- The provider receives at most 20 recent messages and 20 approved memory notes.

## Security limitations
This is a prototype, not authenticated multi-user storage. The session token is kept in browser local storage and acts as a bearer credential. Do not save sensitive information. Before public deployment with a paid provider key, implement real user authentication, per-user authorization, rate limits, usage budgets, CSRF/origin review, secure token handling, database backup/retention controls, monitoring, and a security review. SQLite storage on ephemeral hosting may not persist across restarts or instances; use managed persistent storage before deployment.

## Autonomy boundary
A future planner may propose actions, but tools must be separated by permission scope. External side effects such as sending, buying, deleting, publishing, or changing device/account settings require explicit confirmation. Never claim an action occurred unless a connected tool confirms it.
