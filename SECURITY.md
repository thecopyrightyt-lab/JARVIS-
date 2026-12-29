# Security Policy

## Project status

JARVIS is an early-stage development prototype. It is **not ready for public production use** and must not be trusted with unattended device control, financial activity, account changes, or sensitive personal data.

## Reporting a vulnerability

Please do not publish credentials, private user data, or exploit details in public issues. Contact the repository owner privately through GitHub's available security contact methods.

## Current security limitations

- There is no user login or verified account identity.
- Session tokens are bearer credentials stored in browser local storage and sent in Authorization headers. This reduces URL and browser-history leakage, but anyone who obtains a token can still act as that session.
- Session possession is the only access control for the prototype's conversation and memory endpoints; there is no verified account identity or account recovery.
- There is no production-grade rate limiting, abuse detection, per-user usage budget, account recovery, or account-wide data export/deletion.
- SQLite is suitable for local development but has not been configured with production persistence, backups, or recovery.
- Production HTTPS, strict deployment CORS, monitoring, and operational alerting are not yet configured.

Do not expose a paid AI provider key through a public deployment until these issues have been addressed and reviewed.

## Requirements before public release

- Add real authentication and server-enforced per-account authorization.
- Move session credentials out of URL paths; use secure, appropriately scoped authorization headers/cookies.
- Add rate limits, abuse controls, request-size limits, and per-account usage budgets.
- Add production database persistence, backups, retention controls, and tested recovery.
- Keep API keys in a managed secret store or server-side environment variables.
- Restrict CORS to the actual deployed frontend origin and enforce HTTPS.
- Require explicit confirmation for consequential external actions; maintain an auditable action history and cancellation where possible.
- Provide user controls to inspect, export, and delete account data.
- Review dependencies, run automated security checks, and complete a security review before release.

## Secret handling

Never commit `.env` files, credentials, session cookies, access tokens, private user data, or production database files. If a secret is accidentally committed, revoke and rotate it; deleting the commit alone is not sufficient.