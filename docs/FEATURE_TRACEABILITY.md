# Feature traceability

Status as of 2026-11-11. “Implemented” means a working repository path exists; it does not mean production-ready or legally sufficient.

| Requirement | Current implementation | API / UI / evidence | Status |
|---|---|---|---|
| Authentication and backend role checks | Signed HttpOnly session and role dependencies | `/api/auth/*`; login screen; `backend/app/security.py` | Implemented prototype |
| Institution systems and processing inventory | Systems and activity CRUD with purpose, categories, recipients, retention | `/api/systems`, `/api/activities`; Systems/Inventory | Implemented prototype |
| Consent history and withdrawal simulation | Append events, derived state, recipient propagation records | `/api/consent-events`, `/api/consent-propagations/*`; Consent | Implemented simulation |
| Rights-request workflow | Assignment, verification, decision, exception and history | `/api/rights-requests/*`; Rights requests | Implemented prototype |
| Rules-based readiness assessment | Versioned checks, evidence and effective dates | `/api/assessments`, `/api/rules`; Assessments/Rules | Partial, narrow legal scope |
| Document extraction and human review | Text/PDF/DOCX ingestion, exact quote checking, review corrections | `/api/documents/*`; Document review; tests | Partial; source bytes not retained |
| Explainable privacy risk | Weighted factor scores, confidence, limitations, history and per-activity trend chart | `/api/risks/methodology`, `/api/risks/assessments`; Privacy risk; `backend/app/risk.py` | Implemented heuristic; backend and browser workflows pass |
| Directed data-flow mapping | Edge records link systems and optional processing activities; CRUD authorization and input checks; synthetic seed flows; SVG arrows highlight external destinations and incomplete metadata | `/api/data-flows`; Data flows; `DataFlowMap` in `frontend/src/App.tsx` | Implemented and tested; accessible SVG graph instead of drag-layout library |
| Incident response | No incident schema or workflow | — | Missing |
| Remediation workflow | Assessment-gap task generation, assignment/due date/priority, bounded evidence extraction, comments/history, guarded statuses and separated reviewer approval | `/api/remediation/tasks*`, `/api/remediation/evidence/*`; Remediation | Implemented and covered by backend and browser workflows |
| Retention/deletion simulator | Retention fields only; no simulation or hold records | Inventory only | Partial |
| Tamper-evident audit chain | Audit events exist without linked hashes or verifier | `/api/audit-events`; Audit history | Partial; tamper evidence missing |
| Vendor assessment | Recipients are unstructured text only | — | Missing |
| Privacy impact assessment | No PIA workflow/report | — | Missing |
| Executive dashboard | Core live inventory/request/assessment/review and audit summary | `/api/dashboard`; Overview | Partial; advanced module metrics missing |
| Reproducible research | Synthetic 120-case corpus, scripts, blank independent annotation templates | `research/` | Partial; no independent results |
| Demo scenarios | Inventory, data flow, risk, consent, document, assessment, remediation and rights-request walkthrough | `docs/DEMO_SCRIPT.md` | Partial; incident, retention, vendor and PIA scenarios remain unavailable |
| Team plan and 16-week schedule | Suggested allocation and integration checkpoints | `docs/TEAM_WORK_ALLOCATION.md`, `docs/16_WEEK_EXECUTION_PLAN.md` | Documented proposal |

## Outcome definitions

The risk score is an internal prioritization aid. It must not be interpreted as an objectively validated probability, legal conclusion, compliance result, or certification. Rules results remain readiness outcomes and require qualified human review.
