# API guide

## Privacy risk prioritization

- `GET /api/risks/methodology` returns the version, factor weights, score bands, and warning.
- `POST /api/risks/assessments` accepts an `activity_id` and optional `affected_individuals`, `access_control_maturity` (0–5), `encrypted_at_rest` (boolean), `sharing_arrangement_risk` (0–5), and `incident_history` (0–5). It returns an explained score and persists a historical snapshot.
- `GET /api/risks/assessments?activity_id=ID` lists the newest risk histories (up to 500). Only administrators, privacy officers, and reviewers can create or list assessments. Methodology requires an authenticated user.

See `RISK_METHODOLOGY.md`. These scores are project-defined prioritization aids, not validated measurements or legal conclusions.

## Directed data-flow mappings

- `GET /api/data-flows` lists edges with source/destination names, linked activity, data categories, purpose, recipient, safeguards, external flag, and missing fields.
- `POST /api/data-flows` creates an edge; `PUT /api/data-flows/{flow_id}` replaces its mapping fields; `DELETE /api/data-flows/{flow_id}` removes the mapping.
- Writes require administrator, privacy officer, or records officer. Reads allow those roles plus reviewers. Source and destination must be different existing systems; linked activities must exist.
- Incomplete metadata is reported for categories, purpose, recipient, and safeguards. External status is explicitly entered by the user and should be reviewed against the actual recipient.

## Remediation workflow

- `GET /api/remediation/tasks` lists tasks, lifecycle history, and evidence metadata.
- `POST /api/remediation/tasks` creates a task; `POST /api/remediation/tasks/from-assessment/{assessment_id}` creates one task per new `POTENTIAL_GAP` finding and is idempotent for an assessment/rule pair.
- `PATCH /api/remediation/tasks/{task_id}/details` records assignee, due date, priority, and a history comment. `PATCH /api/remediation/tasks/{task_id}` performs guarded workflow transitions.
- `POST /api/remediation/tasks/{task_id}/evidence` accepts bounded UTF-8 `.txt`, `.pdf`, or `.docx` uploads; raw bytes are discarded after extraction. `GET /api/remediation/evidence/{evidence_id}` provides extracted text to authorized workflow roles.
- `POST /api/remediation/tasks/{task_id}/review` accepts an `APPROVE` or `REJECT` decision and a required reviewer comment. A task must have an assignee and evidence before review; its creator/assignee cannot approve it. Only an approved task can be closed.
- Read: administrator, privacy officer, records officer, reviewer. Create/generate: administrator, privacy officer. Work/evidence/close: administrator, privacy officer, records officer. Approve/reject: administrator, privacy officer, reviewer.

The API is served by FastAPI under `/api`. OpenAPI's interactive description is available at `/docs` while the server is running; the generated OpenAPI JSON is at `/openapi.json`. All request and response bodies use JSON except CSV report downloads and multipart document uploads.

## Authentication and roles

Sign in with `POST /api/auth/login`; the API returns an HttpOnly `privacyops_session` cookie. Send that cookie on subsequent requests. Sign out with `POST /api/auth/logout`; read the current account with `GET /api/auth/me`. Authentication is checked on the server for protected routes.

Roles are `administrator`, `privacy_officer`, `records_officer`, `reviewer`, and `data_principal`. Each endpoint applies its own role check. The data-principal account is restricted to synthetic request records associated with that account. A hidden menu item is not an authorization control.

## Route catalogue

| Route | Purpose | Access |
|---|---|---|
| `GET /api/health` | Liveness and database connectivity | Public |
| `POST /api/auth/login` | Start a session | Public; valid credentials required |
| `POST /api/auth/logout`, `GET /api/auth/me` | End or inspect a session | Authenticated |
| `GET, POST /api/systems` | List and register systems | Administrator, privacy officer, records officer |
| `GET, POST /api/activities` | Read and create processing activities | Read excludes data principal; create: administrator, privacy officer, records officer |
| `GET /api/reports/inventory.csv` | Download the inventory | Authenticated staff; excludes data principal |
| `GET, POST /api/notices` | Read or publish a notice version | Staff and data principal can read; publishing: administrator or privacy officer |
| `GET, POST /api/consent-events` | Inspect or append grant/withdrawal events | Administrator, privacy officer, records officer |
| `GET /api/consent-state/{subject_ref}` | Derive current state and event history | Administrator, privacy officer, records officer |
| `PATCH /api/consent-propagations/{id}` | Record a simulated downstream outcome | Administrator, privacy officer, records officer |
| `GET /api/rights-requests` | List visible requests | Authenticated; data principals see only requests they submitted |
| `POST /api/rights-requests` | Submit a request | Authenticated; data principals may use only synthetic references |
| `PATCH /api/rights-requests/{id}`, `POST /api/rights-requests/{id}/actions` | Assign, verify, escalate, document exceptions, and decide | Administrator, privacy officer, records officer, reviewer |
| `GET, POST /api/assessments` | List or run a dated readiness assessment | Administrator, privacy officer, reviewer |
| `GET /api/assessments/{id}/report` | Download a saved assessment report | Administrator, privacy officer, reviewer |
| `GET /api/rules` | Read the versioned rules registry | Public; contains no workspace records |
| `GET /api/documents`, `GET /api/documents/{id}` | List or read extracted review records | Administrator, privacy officer, records officer, reviewer; principal denied |
| `POST /api/documents/upload` | Upload and analyze a supported document | Administrator, privacy officer, records officer, reviewer |
| `POST /api/documents/analyze` | Analyze supplied text with configured adapter | Administrator, privacy officer, records officer, reviewer |
| `PATCH /api/documents/{id}/review` | Save reviewer decisions and corrections | Administrator, privacy officer, reviewer |
| `DELETE /api/documents/{id}` | Delete stored extracted text and review record | Administrator or privacy officer |
| `GET /api/audit-events` | Read recent audit events | Administrator, privacy officer, reviewer |
| `GET /api/dashboard` | Read aggregate workspace counts | Authenticated |
| `POST /api/dev/bootstrap` | Create the first administrator in an empty local database | Disabled unless local development bootstrap is enabled |

Check the live OpenAPI document for request schemas, validation constraints, and response details. The route table summarizes the current implementation; it is not a separate contract source.

## Example calls

```powershell
$login = Invoke-WebRequest -SessionVariable session -Method Post `
  -Uri http://localhost:8000/api/auth/login `
  -ContentType 'application/json' `
  -Body '{"email":"admin@example.test","password":"YOUR_LOCAL_PASSWORD"}'

Invoke-RestMethod -WebSession $session -Uri http://localhost:8000/api/dashboard
```

Use generated synthetic identities only. Never put passwords, API keys, real student data, or production documents into examples or logs.

## Error handling

Validation errors use HTTP 422. Missing or invalid sessions use 401; an authenticated role without permission receives 403; unknown record IDs receive 404; conflicting unique notice versions receive 409. Error responses are intentionally concise. The health endpoint returns a non-success status if the configured database cannot be reached.

## Scope limits

The OpenAPI schema describes application behavior, not statutory rights or legal deadlines. Rights-request deadlines are configurable per record and are not automatically inferred. Consent delivery statuses and the development bootstrap are local prototype workflows.
