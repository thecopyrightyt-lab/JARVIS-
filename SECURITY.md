# Security Policy

## Supported development state

JARVIS is an early-stage prototype. It is not ready for public production use and must not be trusted with unattended device control, financial activity, account changes, or sensitive personal data.

## Reporting a vulnerability

Please do not publish credentials, private user data, or exploit details in public issues. Contact the repository owner privately through GitHub's available security contact methods.

## Security requirements before production

- Keep API keys and tokens in server-side environment variables or a managed secret store.
- Never commit .env files, credentials, session cookies, or personal data.
- Add authentication and per-user authorization before exposing private conversations.
- Apply request limits, timeouts, input validation, and safe error handling.
- Restrict CORS to the actual deployed frontend origin.
- Require explicit confirmation for consequential external actions.
- Log action metadata without storing secrets or unnecessary message content.
- Provide user controls to inspect, export, and delete stored memory.
- Review dependencies and run automated security checks before release.

## Current limitations

The current chat route is a placeholder and does not call an AI provider. Browser speech features depend on browser support and user-granted microphone permission. No background microphone listening or device control is implemented.
