# Project gap analysis

Reviewed 2026-11-11 against the master upgrade prompt and the checked-in application. The repository started with untracked project files; no pre-existing tracked baseline was available. The current implementation is a local prototype, not a production compliance system.

## Architecture and current state

- **Frontend:** React 19, TypeScript, Vite, Vitest, and Playwright. Screens cover dashboard, inventory, systems, directed data flows, consent, notices, rights requests, document review, privacy risk, remediation, deterministic assessments, rules, and audit history.
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy, PBKDF2 passwords, signed HttpOnly session cookies, server-side role checks, and JSON REST APIs.
- **Database:** SQLite local development and PostgreSQL in Compose. Alembic migrations through `0006_remediation` add historical risk assessments, flow edges, remediation tasks, and evidence. Existing identifiers are integer IDs; several workflow details are JSON snapshots.
- **Evidence/rules:** deterministic versioned readiness rules, source/effective-date register, bounded text/PDF/DOCX extraction, exact evidence quote checks, human review, offline mock provider, and optional provider adapter.
- **Research:** 120 synthetic cases and scripts/templates. Human annotation and adjudication sheets are blank; no independent metrics or provider experiment exist.
- **Tests and CI:** backend pytest, Ruff, frontend Vitest/build, Playwright, and GitHub Actions are present. Latest local run: backend 48 passed; frontend 8 passed; build, Ruff, rule validation, dependency checks, and 3 browser workflows passed. The browser suite applied migrations through `0006_remediation` on a fresh synthetic SQLite database.
- **Git:** all project files were reported as untracked at inspection. Existing `.env` is ignored and was not read or changed.

## Feature status

| Area | Status | Gap / evidence |
|---|---|---|
| Inventory, systems, notices, consent, rights requests | Implemented prototype | Consent downstream propagation is simulated. |
| Deterministic legal readiness rules | Partial | Narrow coverage, human applicability review, recheck current law before reliance. |
| Document analysis | Partial | Exact-span review flow and mock fallback exist; uploaded file bytes are discarded after extraction, so originals are not retained. |
| Privacy risk scoring | Implemented in this upgrade | `privacyops-risk-v1`, weighted 0–100 prioritization heuristic, factor explanations, confidence, role checks, history. Not validated as a scientific measure. |
| Visual data-flow mapper | Implemented in this upgrade | Directed edges link real system/activity records; CRUD is role-checked; SVG flow view marks external sharing and missing purpose/data/recipient/safeguards. Migration `0005_data_flow_edges`; CRUD authorization and rendering covered by tests. |
| Incidents and response actions | Missing | No incident records, timeline, owner assignment, severity method, or incident report. |
| Remediation workflow | Implemented in this upgrade | Assessment `POTENTIAL_GAP` task generation, assignment, dates, evidence extraction, comments/history, role-controlled review and close. Migration `0006_remediation`; workflow and multi-role browser tests pass. |
| Retention and deletion simulation | Partial | Activity-level retention fields exist; no policy records, due-record simulation, holds/exceptions, or deletion audit workflow. |
| Tamper-evident audit chain | Missing | Existing audit rows are not cryptographically linked or verified. |
| Vendor assessment | Missing | Recipient strings exist; no vendor registry/questionnaire/risk/remediation workflow. |
| Privacy impact assessment | Missing | No guided PIA, reviewer decision, or versioned report. |
| Dashboard | Partial | Existing figures are live DB summaries, but incident/vendor/PIA/risk trend panels are absent. Risk history is available in its own screen. |
| Research comparison | Partial | Reproducible synthetic extraction fixtures exist. Independent labels, adjudication, manual-vs-rules-vs-hybrid metrics, and results are pending. |
| Deployment/security | Partial | Compose and CI exist. Rate limiting, lockout, CSRF strategy, audit tamper evidence, recovery exercise, and formal security assessment remain open. |

## Verification

- Backend pytest: 48 passed; one upstream Starlette deprecation warning for the `httpx` test client.
- Frontend Vitest: 8 passed; production TypeScript/Vite build passed.
- Ruff, rule validation, pip check, pip-audit (project package skipped because it is not on PyPI), and npm audit passed.
- Playwright: 3 workflows passed, including external/incomplete data-flow cues, risk assessment, remediation evidence, separate reviewer approval, and closing. Clean test DB migration reached `0006_remediation`; an upgrade from `0005_data_flow_edges` to `0006_remediation` also passed.
- Docker CLI is not installed in this shell, so the current Compose/PostgreSQL runtime could not be checked. Prior Docker smoke test evidence is recorded in implementation status.

## Main risks

1. Legal rule applicability and commencement can change and is not fully automated.
2. Prototype authorization has a single role per user and should receive an independent security review.
3. SQLite/PostgreSQL and migration behavior must be checked from a clean database after schema changes.
4. Risk ratings depend on inventory quality and self-reported controls; they are not calibrated to outcomes.
5. Advanced workflows requested in the prompt remain unimplemented; do not present them as completed.
