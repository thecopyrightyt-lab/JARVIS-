# PROJECT JARVIS — Roadmap

This roadmap separates prototype functionality from production readiness. A feature is complete only after implementation and tests are verified.

## Foundation
- [x] Establish GitHub repository and version control
- [x] Add FastAPI service, health endpoint, and safe configuration template
- [x] Build responsive holographic browser interface
- [x] Add API contract tests and GitHub Actions test workflow

## AI core
- [x] Implement server-side OpenAI chat-completions adapter
- [x] Add request timeout and safe upstream error handling
- [ ] Configure provider credentials in a private server environment
- [x] Add prototype session history with bounded context
- [ ] Add streaming responses and robust retry policy
- [ ] Improve language selection and speech experience for English (India) and Hindi

## Identity, privacy, and reliability — release blockers
- [ ] Add real authentication and account-scoped authorization
- [x] Move session bearer credentials out of URL paths and into Authorization headers
- [ ] Replace prototype bearer sessions with real authentication and account-scoped authorization
- [ ] Add distributed rate limits, abuse protection, and per-account usage budgets
- [ ] Add production database persistence, backups, retention, and recovery tests
- [ ] Add authenticated memory, export, and account-level deletion controls
- [ ] Add monitoring, operational alerts, and dependency/security scanning
- [ ] Enforce HTTPS and strict production CORS allowlist

## Memory and autonomy
- [x] Add prototype opt-in memory notes with inspect/delete controls
- [ ] Add authenticated, account-scoped memory and export controls
- [ ] Add task planner with scoped permissions
- [ ] Require confirmation for external side effects
- [ ] Add auditable action history and cancellation where possible

## Device clients
- [ ] Build native Android client and evaluate a battery-conscious wake-word approach
- [ ] Build Windows client and approved operating-system integrations
- [ ] Add smart-home integrations only through explicitly authorized services

## Release readiness
- [ ] Complete threat model and security review
- [ ] Verify automated tests and dependency checks
- [ ] Configure private provider credentials and usage limits
- [ ] Verify production database, backups, monitoring, and recovery
- [ ] Deploy a restricted preview and complete end-to-end testing
- [ ] Approve public production release only after all release blockers pass

## Current release decision

**Not ready to deploy publicly.** The prototype session token is a bearer credential stored in browser local storage and sent in Authorization headers. There is no real user authentication, production-grade authorization, distributed rate limiting, or production persistence. Keep the API key out of the public repository and do not deploy the current prototype as a public paid-API service.