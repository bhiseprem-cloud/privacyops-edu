# Project limitations

PrivacyOps Edu is an educational prototype for synthetic scenarios. It is not legal advice, a compliance certification, or evidence that an institution meets any law.

## Product and data limits

- Risk scores are a project-defined, weighted prioritization heuristic. The weights and bands have not been calibrated against incident outcomes or independently validated. Inputs include self-reported control ratings; missing values use defaults and lower confidence.
- A basic backend-backed data-flow mapper now exists, but it is an accessible SVG view without React Flow features such as drag layout. The remediation task and approval workflow passed backend and browser workflow checks; remediation links to reassessment are still manual. Incident management, full retention/deletion simulation, tamper-evident audit chaining, vendor assessments, and PIAs are not implemented yet. See `FEATURE_TRACEABILITY.md` and `IMPLEMENTATION_ROADMAP.md`.
- Consent propagation records are simulation records; they do not send requests to downstream systems. Deletion of production data is not implemented.
- Document source bytes are not retained after extraction. Document findings are candidate evidence and require human review.
- Legal rules cover a limited subset of requirements. Applicability, exceptions, effective dates, and notifications require current authoritative-source checks and qualified human review.
- The app currently uses integer identifiers, a single role string per user, and JSON fields for some lists and history snapshots. This differs from the initial normalized UUID schema proposal.

## Research limits

- The 120-case corpus is synthetic and author-generated. Independent annotation sheets and adjudicated ground truth remain blank.
- Stored mock predictions are deterministic fixtures, not results from a language model. There are no reported precision/recall/F1, false-negative, evidence-grounding, unsupported-claim, or time-comparison results.
- No result may be generalized to real notices, institutions, or legal outcomes. Populate genuine blinded labels and record methodology before reporting metrics.

## Security and operations limits

- The project has not had a formal penetration test or independent security review.
- Rate limiting, lockout controls, MFA, a deliberate CSRF token strategy, tested backups/recovery, and tamper-evident audit storage remain pending.
- Docker Compose is for local demonstration. HTTPS, production secrets management, secure cookie configuration, monitoring, backups, access governance, and incident operations are needed before deployment.
- Only synthetic or specifically authorized documents and records should be used in demonstrations. Never place real student data or secrets in source control or research fixtures.

See `THREAT_MODEL.md`, `TEST_PLAN.md`, and `IMPLEMENTATION_STATUS.md` for specific controls and verification records.
