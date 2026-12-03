# Demo script (10–12 minutes)

1. Start API and web app using the README. Show `/api/health` and OpenAPI.
2. Sign in using a locally bootstrapped administrator or demo seed account.
3. Show the seven synthetic educational activities, register or review a directed flow from admission/ERP through LMS, and mark a synthetic third-party destination as external. Show that missing safeguards or purpose are flagged until completed.
4. Open a processing activity and run an assessment; explain ruleset version, source, evidence reference, and effective date.
5. Show that a requirement scheduled for 2027-05-14 is not marked active in 2026, and that missing evidence is insufficient evidence rather than a legal violation.
6. Show versioned notice, consent event APIs and derived state, emphasizing grant/withdraw events are separately stored.
7. Show rights request fields, configurable deadline, and status history.
8. In `/docs`, demonstrate the offline document extraction endpoint with synthetic text and an adversarial instruction; show exact quotes and human-review warning.
9. Open **Privacy risk**, create an assessment for a synthetic activity, and show how the factor weights, missing-input confidence, and versioned history are explained. Reassess after changing a safeguard rating and compare the saved snapshots. Explain that this is a project-defined heuristic.
10. Open **Remediation**, generate a task from a potential assessment gap, assign the records role, attach synthetic evidence, request review, sign in as a separate reviewer to approve or reject with a comment, then close an approved task.
11. Close with limitations: sample rules, simulated downstream propagation, no legal certification, synthetic dataset, and remaining controls. Incident, retention/deletion simulation, tamper-evident audit, vendor assessment, and PIA modules remain future work.
