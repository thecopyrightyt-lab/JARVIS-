# PROJECT JARVIS — Roadmap

## Foundation
- [x] Establish GitHub repository and version control
- [x] Add FastAPI service, health endpoint, and safe configuration template
- [x] Build responsive holographic browser interface
- [x] Add API contract tests and GitHub Actions test workflow

## AI core
- [x] Implement server-side OpenAI chat-completions adapter
- [x] Add request timeout and safe upstream error handling
- [ ] Configure provider credentials in a private server environment
- [ ] Add authentication, per-user isolation, rate limits, and usage budgets
- [x] Add prototype session history with bounded context
- [ ] Add streaming responses and robust retry policy
- [ ] Add speech-to-text and text-to-speech improvements for English (India) and Hindi

## Memory and autonomy
- [x] Add prototype opt-in memory notes with inspect/delete controls
- [ ] Add authenticated, account-scoped memory and export controls
- [ ] Add task planner with scoped permissions
- [ ] Require confirmation for external side effects
- [ ] Add auditable action history and cancellation where possible

## Device clients
- [ ] Build Android client and evaluate a battery-conscious wake-word approach
- [ ] Build Windows client and approved operating-system integrations
- [ ] Add smart-home integrations only through explicitly authorized services

## Release readiness
- [ ] Security review, dependency review, and secret scanning
- [ ] Strict production CORS allowlist and HTTPS
- [ ] Deployment, monitoring, backups, and recovery plan

The current session token is a bearer credential stored in browser local storage. This prototype has no user authentication and is not safe for sensitive data or public paid-API deployment. Add authentication, abuse controls, and a security review before production. Do not mark a milestone complete until implementation and tests have been verified. The repository is public; keep credentials and personal data out of Git.
