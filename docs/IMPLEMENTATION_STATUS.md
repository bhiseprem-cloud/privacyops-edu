# Implementation status

Status snapshot: 2026-11-11. PrivacyOps Edu is a tested local research prototype. The current work expands the requested capstone workflows, but it does not establish legal compliance or production readiness.

## Implemented

- FastAPI API, React/TypeScript interface, SQLAlchemy persistence, SQLite/PostgreSQL configuration, Alembic migrations, Docker Compose configuration, and CI workflow.
- Login/logout, salted PBKDF2 password hashes, signed HttpOnly session cookies, role checks, and audit events.
- Processing inventory with data subject groups, collection sources, recipients, transfer locations, retention triggers, deletion methods, and a children-data flag. Inventory CSV includes the expanded fields.
- Versioned notices, append-only consent history, effective consent state, and per-recipient withdrawal propagation records. Propagation is a simulated delivery workflow with pending/succeeded/failed states; it does not contact processors.
- Rights requests with submit, assign, verify, escalate, exception, decision, and note actions. Decisions require verification; the action log records actor, time, action, and details.
- Versioned deterministic readiness checks with effective dates, evidence references, and explicit insufficiency outcomes. Results are readiness aids and not legal findings.
- Overview dashboard metrics derived from database records: systems, activities, open requests, saved assessments, activities with retention periods, latest consent states, pending document reviews, assessment outcomes, findings requiring review, and recent audit events. Data-principal sessions receive no audit preview.
- Versioned `privacyops-risk-v1` 0–100 project-defined prioritization method, with weighted factor explanations, cautious defaults, input-completeness confidence, role-checked API, and persistent historical snapshots. It is not a scientifically validated measure or legal finding; see `docs/RISK_METHODOLOGY.md`.
- Directed data-flow edges link registered systems and optional activities, store categories, purpose, recipient, safeguards, and external-sharing flag, and support role-checked create/update/delete. The SVG UI renders stored edges and calls out incomplete mappings. Migration `0005_data_flow_edges` and its API/authorization tests pass.
- Synthetic seed now includes admissions, SIS, LMS, attendance, examinations, library, finance, payment, and cloud systems plus internal and external flow examples; no real student records are included.
- Remediation task workflow includes assessment-gap task generation, assignment and due dates, bounded evidence extraction, history, distinct reviewer approval/rejection, and close-after-approval. Migration `0006_remediation`; backend and multi-role browser workflow tests pass.
- Bounded `.txt`, `.pdf`, and `.docx` extraction, content-type/signature checks, extraction limits, stored extracted text and hash, reviewer corrections, audit records, and delete controls. Raw upload bytes are not retained.
- Offline mock document extractor and optional OpenAI-compatible adapter. Candidate evidence is exact-quote checked and stays pending human review.
- 120-case synthetic research corpus, blinded annotation sheets for two annotators, an adjudication template, matched deterministic/offline-mock predictions, and a scoring script.
- API guide, data dictionary, rules catalogue, research-package guide, and root-level seed/rules-validation scripts. The data dictionary records the current JSON-field and single-role schema simplifications.

## Research status

The dataset manifest records 120 cases and hash `3cc7ea17899a0643e700cde8b220a94174a80bbf7172760b43033de9d6935962`. Both annotator sheets are intentionally blank and contain the same case IDs and texts. The adjudicated reference is also blank. No independent human labels or accuracy metrics exist yet. Have two annotators complete their blinded sheets independently, then adjudicate disagreements before reporting comparative metrics.

The current matched mock output is a deterministic local fixture, not a language model. No external AI provider run has been made because no provider key is configured. Do not describe mock output or author-generated dataset labels as comparative AI results. See `research/DATASET.md` and `research/METHODOLOGY.md` for the labeling procedure and exact scoring command.

## Prior baseline verification (before risk-assessment changes)

- Backend: 36 tests passed on each of three consecutive runs after the final API changes. Ruff passed. Pytest reports one non-failing upstream Starlette deprecation warning about the `httpx` test client.
- Frontend: all 5 Vitest tests passed; the suite also passed three consecutive runs. The production TypeScript/Vite build passed after the final source changes.
- Browser/accessibility: both Playwright workflows passed on each of three consecutive clean runs. Axe WCAG 2.1 A/AA checks passed across administrator overview, inventory, document review, mobile inventory, and data-principal rights-request views. No browser page errors were detected. Test servers default to dedicated ports 18080 and 15173 to avoid colliding with a local app; both are configurable.
- Database: each final browser run applied migrations through `0003_workflow_expansion` and seeded a fresh synthetic database. A separate upgrade from `0002_activity_applicability` to head preserved an existing activity, applied defaults for new fields, and created the three workflow tables. These checks predate migration `0004_risk_assessments`.
- Rules and dependencies: `scripts/validate_rules.py` passed; `pip check` found no broken requirements; `pip-audit --skip-editable` found no known advisories for scanned packages (the editable project itself is skipped); `npm audit --audit-level=high` found zero vulnerabilities. Compose configuration validation passed.
- Docker runtime: the Docker build and isolated PostgreSQL smoke test were verified on 2026-11-04. They could not be repeated on 2026-11-11 because the Docker CLI is unavailable in this Codex shell; the user's PowerShell also reported that the Docker Desktop Linux-engine pipe was missing. Start Docker Desktop before running Compose commands.

The exact commands and limitations are in `docs/TEST_PLAN.md`.

## Verification of feature upgrades (2026-11-11)

- Backend: 48 pytest tests passed; Ruff and rules validation passed; `pip check` found no broken requirements. Pytest reported one upstream Starlette deprecation warning for its `httpx` test client.
- Frontend: all 8 Vitest tests passed; TypeScript/Vite production build passed.
- Playwright: all 3 workflows passed, including data-flow and risk screens and remediation evidence/reviewer/close flow. Axe checks in the browser suite passed on tested views; no page errors were detected.
- Database: clean Playwright setup applied migrations through `0006_remediation` and seeded synthetic data. A separate database upgrade from `0005_data_flow_edges` to `0006_remediation` passed. Existing `privacyops.db` was not used.
- Dependencies: `npm audit --audit-level=high` found zero vulnerabilities. `pip-audit --skip-editable` found no advisories for scanned packages; the editable project itself is skipped because it is not on PyPI.
- Docker Compose/runtime was not checked in this turn because the Docker CLI is not installed. Earlier Docker build and PostgreSQL smoke results are recorded in the baseline section above.

## Remaining work and limits

- Complete the two independent annotation files and adjudicated reference before producing manual-versus-method metrics. Run an explicitly configured external model only if the project chooses to do so; using one may incur provider charges.
- Consent propagation records simulated outcomes; it does not call downstream systems or retry through a real queue.
- Incident response, full retention/deletion simulator, tamper-evident audit chain, vendor assessment, and PIA are not implemented. See the roadmap and traceability matrix.
- Manual annotations remain blank. An independent second annotator and subsequent adjudication must be completed by the project team before reporting manual-versus-method accuracy or agreement. No external AI model has been run; provider use requires a configured key and may incur charges.
- The schema remains less normalized than the initial proposal: one role string per user, JSON lists/snapshots for categories and workflow details, activity-level retention fields, and AI extraction metadata embedded in reviewed documents. These trade-offs and their consequences are documented in `docs/DATA_DICTIONARY.md`; production normalization would require further migrations.
- Legal coverage and applicability logic are deliberately narrow. A qualified reviewer must assess legal applicability, exceptions, and child-related processing. This is not a legal opinion or compliance certificate.
- Production hardening remains: add rate limiting and lockout controls, MFA if required, a CSRF token strategy, tamper-evident audit storage, and tested backup/recovery. Set a unique strong `APP_SECRET`, secure cookies, HTTPS, and production secrets before deployment. No penetration test or formal security audit has been performed.
- Docker image build and isolated PostgreSQL runtime smoke test passed in the prior baseline. Current interactive local workflows are covered by the Playwright browser suite.

## Legal baseline

Official sources and the commencement schedule, including the English corrigendum, were checked on 2026-11-11. Recheck subsequent corrigenda and notifications before relying on dates. Legal applicability requires qualified human review; see `docs/LEGAL_REQUIREMENTS_REGISTER.md` and `docs/RULES_CATALOGUE.md`.


