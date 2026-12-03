# 16-week execution plan

Suggested schedule for three students. The repository already has a working baseline; weeks 1–3 focus on verification and architecture before adding the remaining capstone modules. Re-plan from actual team velocity at each checkpoint.

| Week | Focus and deliverable | Checkpoint |
|---:|---|---|
| 1 | Audit repository, confirm requirements, run clean install/tests, assign owners | Gap analysis and environment reproducibility |
| 2 | Review schema/API, security boundaries, legal register, interface contracts | Architecture and migration review |
| 3 | Complete risk scoring and risk history screen/API; document method and limitations | Unit/API tests and reviewer walkthrough |
| 4 | Verify flow migration and API on clean/upgrade databases; review permissions and constraints | Migration upgrade/downgrade review |
| 5 | Improve accessible flow layout and editing from real API records | End-to-end flow creation/edit/delete |
| 6 | Complete risk and external-recipient/incomplete-metadata demos | Synthetic data and scoring-method review |
| 7 | Verify remediation task lifecycle, evidence, comments, and reviewer approval on clean/upgrade databases | Role-transition tests (implemented and passing; reassessment is manual) |
| 8 | Harden remediation UX and link subsequent assessments to task history | Integration checkpoint |
| 9 | Implement incident register, configurable severity, timeline and actions | Simulated incident workflow review |
| 10 | Add approval/escalation and report output; avoid automatic legal-notice conclusions | Incident demo and API review |
| 11 | Implement retention policies, holds/exceptions and safe deletion simulation | Verify no real deletion path exists |
| 12 | Add hash-linked audit events and integrity verifier | Tamper/change/delete test cases |
| 13 | Implement synthetic vendor questionnaire and evidence review | Vendor finding and remediation demo |
| 14 | Implement guided PIA and structured evidence-linked report | Human-review and history review |
| 15 | Research annotation/adjudication if independent reviewers are available; run reproducible evaluation | Only report measured results; otherwise leave pending |
| 16 | Security review, clean DB migration, Compose and E2E checks, documentation and viva practice | Final quality-gate review and limitations signoff |

## Weekly integration routine

At the end of each week, integrate the API and UI, apply migrations to a clean database, run relevant tests, review role enforcement, update `FEATURE_TRACEABILITY.md`, and record actual blockers. If schedule slips, finish a complete reliable slice before starting another advanced module.
