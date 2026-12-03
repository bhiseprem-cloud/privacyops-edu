# Test plan and results

Verification snapshot: 2026-11-11. Tests use synthetic records and isolated SQLite databases. The first table below is the earlier baseline before migrations `0004`–`0006`; latest results are recorded afterward.

## Earlier baseline results

| Area | Test | Result |
|---|---|---|
| Rules and evidence | `python -m pytest -q` | 36 passed on each of 3 consecutive runs after final backend changes, including date boundaries, evidence handling, roles, rights actions, propagation outcomes, document ingestion/review, dashboard aggregation, and research harness checks. One upstream Starlette deprecation warning for the `httpx` test client appears on each run. |
| Python style | `python -m ruff check backend scripts` | Passed; no lint findings. |
| Rules registry | `python scripts/validate_rules.py` | Passed; 3 rules have unique IDs, required metadata, HTTPS sources, parseable dates, human-review flags, and repeatable outputs at selected dates. |
| Frontend behavior | `npm run test` | 5 passed; the suite also passed on 3 consecutive runs. |
| Production frontend | `npm run build` | Passed after final source changes; TypeScript check and Vite production bundle completed. |
| Browser workflows | `npm run test:e2e` | 2 Playwright workflows passed on each of 3 consecutive runs: administrator inventory/consent/rights/document-review flow and data-principal access restrictions. Overview assertions cover retention, findings, and recent audit panels. No page errors were detected. |
| Accessibility | Axe WCAG 2.1 A/AA checks in Playwright | No violations across administrator overview, inventory, document review, mobile inventory, and data-principal rights-request views. The workflow suite was repeated three times. |
| Fresh database migration | Playwright setup runs Alembic and seed on a fresh isolated SQLite DB | Passed on each of the three final browser runs; reached `0003_workflow_expansion`. |
| Existing database upgrade | Upgrade an activity-bearing DB from `0002_activity_applicability` to head | Passed. The existing activity remained; new fields received defaults; `consent_propagations`, `request_actions`, and `reviewed_documents` were created. |
| Python dependencies | `python -m pip check`; `python -m pip_audit --skip-editable` | Passed: no broken requirements and no known advisories for scanned PyPI dependencies. The local editable project is skipped by the advisory service. |
| JavaScript dependencies | `npm audit --audit-level=high` | Passed: zero vulnerabilities reported. |
| Compose configuration | `docker compose config --quiet` | Passed on 2026-11-11. |
| Docker build and runtime | `docker compose build`; isolated PostgreSQL Compose smoke test | Passed on 2026-11-04: both images built, PostgreSQL migrated to `0003_workflow_expansion`, API health/docs and web root returned HTTP 200, and seeded administrator login reached the dashboard. Not repeated on 2026-11-11 because Docker is unavailable in this Codex shell; the user's PowerShell reported that the Docker Desktop Linux-engine pipe was missing. |
| Human research labels | Independent annotation and adjudication | Pending. The 120-case blinded sheets are prepared but intentionally blank; no agreement or accuracy scores are reported. |
| External AI comparison | OpenAI-compatible provider run | Pending. No API key is configured. The offline mock is a deterministic fixture, not a language model. |

## Latest feature-upgrade verification (2026-11-11)

| Area | Result |
|---|---|
| Backend | `python -m pytest -q`: 48 passed; one upstream Starlette `httpx` deprecation warning. |
| Python style and rules | `python -m ruff check backend scripts`, `python scripts/validate_rules.py`, and `python -m pip check`: passed. |
| Frontend | `npm run test`: 8 passed; `npm run build`: passed. |
| Browser | `npm run test:e2e`: 3 passed, including new data-flow, risk, evidence upload, separated review, and close flow. Axe checks passed on the tested views; no page errors were recorded. |
| Migrations | Fresh isolated browser DB migrated through `0006_remediation`; separate upgrade from `0005_data_flow_edges` to `0006_remediation` passed. |
| Dependency scan | `npm audit --audit-level=high`: zero vulnerabilities. `python -m pip_audit --skip-editable`: no advisories for scanned dependencies; local project is not published to PyPI and was skipped. |
| Docker | Not run in the latest pass because `docker` is not installed in this shell. Existing Docker/PostgreSQL smoke result is from 2026-11-04. |

## Repeat the checks locally (PowerShell)

Run from the repository root after installing project dependencies:

```powershell
$env:PYTHONPATH = 'backend'
python -m pytest -q
python -m ruff check backend scripts
python scripts/validate_rules.py
python -m pip check
python -m pip_audit --skip-editable
Set-Location frontend
npm run test
npm run build
npm audit --audit-level=high
npm run test:e2e
```

For a repeated stability check, run the backend test command three times, the frontend test command three times, and the browser suite three times. The Playwright setup creates a fresh synthetic test database.

The browser suite defaults to API port `18080` and web port `15173` so it does not take over the normal app ports. Override `PRIVACYOPS_TEST_API_PORT` or `PRIVACYOPS_TEST_WEB_PORT` if either is occupied. The test API's allowed `CORS_ORIGINS` is scoped to the test web origin.

## Research comparison is gated on real annotations

Give `research/annotations/annotator_a_BLINDED.csv` and `research/annotations/annotator_b_BLINDED.csv` to separate annotators. They should not discuss cases until both files are complete. Resolve disagreements into `research/annotations/adjudicated_REFERENCE.csv`, then run:

```powershell
$env:PYTHONPATH = 'backend'
python research/evaluate.py --score
```

The scoring command refuses an incomplete reference. The current local mock predictions are useful only for pipeline regression; an external-model comparison needs a configured provider and must record its model and prompt versions.

## Limits of these results

These results verify the tested paths, not every possible input or production configuration. Dependency advisory scans are not a penetration test. Axe checks cover the views listed above and do not replace manual keyboard, screen-reader, and usability review. Legal coverage is limited and requires qualified legal review. The Docker images and isolated PostgreSQL stack were last verified on 2026-11-04; current Docker verification is pending a running engine and Docker CLI.

