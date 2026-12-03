# Implementation roadmap

Updated 2026-11-11. Priorities reflect the checked-in repository. This roadmap distinguishes shipped behavior from future work and makes no claim of legal certification or production readiness.

| Priority | Work | State / acceptance evidence |
|---|---|---|
| P0 | Preserve core prototype; complete architecture/gap/traceability documentation | Gap analysis and feature traceability published. |
| P1 | Transparent, explainable, persisted risk assessment | Implemented as `privacyops-risk-v1`; unit, API, frontend, and browser workflows pass. |
| P1 | Verify current migration chain and backend/frontend checks | Backend 48 tests, frontend 8 tests, TypeScript/Vite build, Ruff, rules validation, pip check, pip audit, npm audit, and Playwright pass. Clean migration reaches `0006_remediation`; Docker/PostgreSQL unavailable here. |
| P2 | Extend directed data-flow edges with stronger graph layout, metadata validation, and interaction | Persistence, CRUD API, SVG arrows, external-sharing/incomplete-data cues, synthetic flows, and tests are implemented. Evaluate drag-layout support if it materially helps the demonstration. |
| P2 | Remediation task lifecycle, owner, due date, evidence, reviewer approval, reassessment link | Task generation, assignment, evidence, history, and separate reviewer approval are implemented and tested. Reassessment remains a manual step. |
| P2 | Incident register, timeline, actions, configurable severity/notifications, human approval, report | Not started. Simulated incidents only; do not assert legal notice obligations automatically. |
| P2 | Retention policies, policy exceptions/holds, due-record simulation, downstream deletion audit | Partial inventory fields only. Simulate deletion; do not connect to real production systems. |
| P3 | Tamper-evident audit hash chain and verification | Not started. Add transaction-safe canonical hashing, integrity tests, and careful documentation of limits. |
| P3 | Vendor register/questionnaires, evidence, reviews, findings, remediation | Not started. Synthetic vendor data only. |
| P3 | Guided PIA with evidence references, history, reviewer decision, structured report | Not started; explicitly not a legal certification. |
| P3 | Research evaluation with independent labels/adjudication and results | Corpus/scripts exist; wait for genuine annotation. Never fabricate metrics. |
| P4 | Production security and operability | Rate limit/lockout, CSRF decision, secure headers/cookies, dependency review, backups/recovery, security testing, clean migration and Compose verification. |

## Next implementation sequence

1. Implement the incident register and timeline with simulated notifications and human-reviewed decisions.
2. Add retention holds, exceptions, due-record simulation, and downstream deletion audit without any real deletion path.
3. Add transaction-safe hash-linked audit events and integrity verification, then vendor assessment and PIA workflows.
4. Improve accessible flow editing/layout if user walkthroughs show it is needed; remediation reassessment remains a manual step.
5. Complete independent research labeling before producing comparative results.
6. Re-run the clean/upgrade migration, role, upload, and workflow checks; run Docker Compose checks when Docker is available and update status from observed results.

## Integration checkpoints

- Every schema change includes a reversible Alembic migration and clean/upgrade-path verification.
- Every mutating API enforces role authorization, validates inputs, and writes its audit record in the same transaction.
- Every frontend action has a working API path and visible pending/error/empty states.
- Each phase updates `docs/FEATURE_TRACEABILITY.md`, user/demo guidance, and tests.
