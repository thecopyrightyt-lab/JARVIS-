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
- [ ] Add conversation/session history
- [ ] Add streaming responses and robust retry policy
- [ ] Add speech-to-text and text-to-speech improvements for English (India) and Hindi

## Memory and autonomy
- [ ] Add opt-in persistent memory with inspect/export/delete controls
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

Do not mark a milestone complete until its implementation and tests have been verified. The repository is public; keep credentials and personal data out of Git.
