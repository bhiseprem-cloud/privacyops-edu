# PrivacyOps Edu

PrivacyOps Edu is an evidence-grounded DPDP compliance engineering prototype for Indian educational institutions. It provides a local working application for inventorying synthetic processing activities, recording notices and consent events, tracking rights requests, and running versioned deterministic readiness checks.

**Scope:** This software is a compliance-assistance prototype. It does not provide legal advice, legal certification, or a guarantee of compliance. Every result requires human review. Use synthetic records only.

## Current implementation

- FastAPI REST API with OpenAPI at `/docs`; React/TypeScript/Vite responsive workspace.
- SQLAlchemy schema for SQLite local development or PostgreSQL; Alembic migration; Docker Compose.
- PBKDF2 password hashes, signed eight-hour HttpOnly SameSite=Lax sessions, and server-side role checks.
- Inventory, notices, append-only consent events, configurable rights-request records, audit history, and saved assessments.
- Expanded inventory fields, per-recipient consent-withdrawal propagation simulation, and auditable rights-request actions.
- Deterministic ruleset with official source links, effective dates, evidence references, and readiness outcomes.
- Live overview summaries for inventory retention, current consent state, pending document review, saved assessment outcomes, and recent audit events.
- Explainable, versioned privacy risk prioritization with factor contributions, input completeness, and saved reassessment history. The method is a project-defined heuristic, not a validated scientific or legal measure.
- Directed data-flow edge records connected to registered systems and activities, with an SVG view, external-sharing flags, and incomplete-metadata cues.
- Remediation tasks can be generated from potential assessment gaps, assigned, supported by bounded evidence uploads, reviewed by a separate authorized user, and closed with a recorded history.
- Bounded `.txt`, `.pdf`, and `.docx` extraction, saved human corrections, an offline mock extractor, and an optional OpenAI-compatible adapter with exact quote validation.
- Synthetic seed data, backend tests, and GitHub Actions.

Several requested capstone workflows remain incomplete, including incident management, retention/deletion simulation, tamper-evident audit chaining, vendor assessments, and PIA. See the [gap analysis](docs/PROJECT_GAP_ANALYSIS.md), [traceability](docs/FEATURE_TRACEABILITY.md), [roadmap](docs/IMPLEMENTATION_ROADMAP.md), and [implementation status](docs/IMPLEMENTATION_STATUS.md).

## Quick start (local SQLite)

Requirements: Python 3.12+; Node.js 22+ and npm. PostgreSQL/Docker are optional locally.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Edit `.env` and set a unique `APP_SECRET` (32+ random characters) and `BOOTSTRAP_ADMIN_PASSWORD` (14+ characters). Start the API:

```powershell
$env:PYTHONPATH = 'backend'
New-Item -ItemType Directory -Force .tmp | Out-Null
$env:DATABASE_URL = 'sqlite:///./.tmp/privacyops_demo.sqlite'
python -m alembic upgrade head
python -m app.seed
python -m uvicorn app.main:app --reload
```

The commands above use a separate synthetic demo database, leaving any older `privacyops.db` untouched. Seed accounts all use `LocalDemoOnly123!`; demonstration only, never for public deployment. For an empty database without demo accounts, omit `python -m app.seed` and bootstrap with `Invoke-RestMethod -Method Post http://localhost:8000/api/dev/bootstrap`. The `python -m` form avoids stale Windows command launchers if the project folder was moved.

Start the frontend in another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>; API docs: <http://localhost:8000/docs>; health: <http://localhost:8000/api/health>.

## Docker Compose

Copy `.env.example` to `.env`, set `APP_SECRET`, `BOOTSTRAP_ADMIN_PASSWORD`, and `POSTGRES_PASSWORD`, then run:

```powershell
docker compose up --build -d
docker compose exec api python -m alembic upgrade head
```

Create the first admin through `docker compose exec api python -m app.bootstrap`, or load demo accounts with `docker compose exec api python -m app.seed`. In Compose, the API is published at port 8010 and the web app at 5173; the web image is built with that API address. This avoids colliding with a local development API on port 8000. This is not a hardened public deployment. HTTPS, secure cookies, secrets, CORS, backups, logging, and database controls are required before deployment.

## Tests

```powershell
$env:PYTHONPATH = 'backend'
python -m pytest -q
python -m ruff check backend
python -m pip_audit --skip-editable
cd frontend
npm run test
npm audit --audit-level=high
npm run build
npm run test:e2e
```

See [test plan](docs/TEST_PLAN.md). The vulnerability audits use public advisory services; audit success is not a security audit, and the automated checks are not a full application security review.

## Project references

- [User guide](docs/USER_GUIDE.md) and [demo script](docs/DEMO_SCRIPT.md)
- [API guide](docs/API.md), [data dictionary](docs/DATA_DICTIONARY.md), and [ER diagram](docs/ER_DIAGRAM.md)
- [Rules catalogue](docs/RULES_CATALOGUE.md), [legal requirements register](docs/LEGAL_REQUIREMENTS_REGISTER.md), and [traceability matrix](docs/LEGAL_TRACEABILITY_MATRIX.md)
- [Research package](research/README.md), annotation method, dataset notes, and paper draft
- [Risk methodology](docs/RISK_METHODOLOGY.md), [team allocation](docs/TEAM_WORK_ALLOCATION.md), [16-week plan](docs/16_WEEK_EXECUTION_PLAN.md), and [project limitations](docs/PROJECT_LIMITATIONS.md)
- [Implementation status](docs/IMPLEMENTATION_STATUS.md), [test plan](docs/TEST_PLAN.md), and [threat model](docs/THREAT_MODEL.md)

## API overview

All endpoints use `/api`. Key routes: `/api/auth/login`, `/api/auth/me`, `/api/systems`, `/api/activities`, `/api/data-flows`, `/api/notices`, `/api/consent-events`, `/api/consent-state/{subject_ref}`, `/api/rights-requests`, `/api/assessments`, `/api/risks/methodology`, `/api/risks/assessments`, `/api/remediation/tasks`, `/api/rules`, `/api/documents/analyze`, and `/api/audit-events`. OpenAPI is available at `/docs`.

## Legal baseline

The rule registry links [India Code's DPDP Act, 2023](https://www.indiacode.nic.in/bitstream/123456789/22037/1/a2023-22.pdf), MeitY's [Digital Personal Data Protection Rules, 2025 Gazette](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf), and [commencement notification G.S.R. 843(E)](https://egazette.gov.in/WriteReadData/2025/267647.pdf). Verified 2026-11-02. MeitY's official register records publication on 14 November 2025; the Gazette notification is dated 13 November. On that publication-date basis, principal provisions and Rules 3, 5–16, 22–23 are scheduled eighteen months later (14 May 2027); Act section 6(9), section 27(1)(d), and Rule 4 have one-year dates (14 Nov 2026). Check subsequent corrigenda and notifications. Detailed applicability is a human/legal decision; see the [legal register](docs/LEGAL_REQUIREMENTS_REGISTER.md).

## Research

Research plans, a 120-case synthetic corpus, blinded annotation sheets, evaluation scripts, and paper draft belong in `research/`. The offline deterministic and mock predictions cover the same cases; the mock is not an AI-model experiment. Complete the independent annotation and adjudication files before reporting comparative metrics. Consult [implementation status](docs/IMPLEMENTATION_STATUS.md) for current limitations.

## Troubleshooting

- **401:** sign in first; session cookies are HttpOnly and must be sent with credentials.
- **Bootstrap 503:** set a unique non-default password of at least 14 characters.
- **Cannot import `app`:** set `PYTHONPATH=backend`.
- **`npm` says `package.json` is missing:** the frontend manifest is in `frontend`; from the project root run `cd frontend` before `npm install` or `npm run dev`.
- **`WinError 10013` while starting Vite:** the dev server is configured to bind to `127.0.0.1`. For local development, run `npm run dev` from `frontend` and leave the API on port `8000`. Docker Compose publishes the API on port `8010` and builds the web image with that address.
- **Migration failure:** confirm `DATABASE_URL`; run `python -m alembic current` then `python -m alembic upgrade head`. If you moved the project folder, use `python -m` for Alembic and Uvicorn because the generated `.exe` launchers can retain the old absolute path. Always migrate before running the seed command.
- **CORS:** local UI is expected at `http://localhost:5173`.
- **No AI key:** mock extraction works offline. Never send real student records to a provider.



