# PROJECT JARVIS — Roadmap

## Foundation
- [x] Establish public Git repository and version control
- [x] Add minimal FastAPI service, health endpoint, and safe configuration template
- [ ] Add automated backend tests and CI
- [ ] Add responsive holographic web client

## AI core
- [ ] Implement authenticated server-side AI provider adapter
- [ ] Add streaming responses, timeouts, retries, and safe error handling
- [ ] Add conversation/session handling and rate limits
- [ ] Add speech-to-text and text-to-speech with English (India) and Hindi support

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
- [ ] Authentication and production CORS allowlist
- [ ] Deployment, monitoring, backups, and recovery plan

Do not mark a milestone complete until its implementation and tests have been verified. The repository being public means all committed source and documentation are visible; keep credentials and personal data out of Git.
