# Legal traceability matrix

| Product feature | Legal source / engineering basis | Registry implementation | Evidence / user outcome | Human reviewer |
|---|---|---|---|---|
| Retention inventory | DPDP Act 2023 s.8(4), scheduled 18 months after Gazette publication | INV-001 | Retention value and evidence refs; otherwise `INSUFFICIENT_EVIDENCE` | Confirm record class, purpose, necessity, exceptions and retention policy. |
| Versioned notice | DPDP Rules 2025 r.3, scheduled 18 months after Gazette publication | NOTICE-001 | Linked notice ID and purpose recorded; adequacy not machine-certified | Review notice text, required content, presentation and actual processing. |
| Processing-ground documentation | Recommended engineering control associated with Act ss.6–7 | CONSENT-001 | Unassessed → `INSUFFICIENT_EVIDENCE`; expressly flagged ground → `POTENTIAL_GAP` | Determine actual legal basis and whether Act applies; consent is not assumed universal. |
| Consent history | Product workflow for purpose-specific grant/withdrawal history | Append-only ConsentEvent model/API | Each event preserved; effective state derived from latest event; propagation status recorded | Confirm notice/version linkage, authority, and downstream handling. |
| Rights workflow | Act ss.11–14, scheduled commencement; optional dates are user-configured | RightsRequest model/API | Request type, verification, assignment, status, history, optional deadline | Confirm applicable right, exceptions, process, and legally applicable deadline. |
| Assessment record | Engineering reproducibility control | Assessment snapshot | Ruleset version, timestamp, evaluator and evidence-linked outcomes | Review source, evidence relevance and current applicable law. |

The official G.S.R. 843(E) commencement notification is dated 13 November 2025. MeitY's document index records Gazette publication on 14 November 2025; this matrix uses that publication date for anniversary calculations. The English Rules corrigendum G.S.R. 892(E) was checked on 2026-11-11; it does not change the commencement dates or the provision text represented by these checks. Rule 4 and Act ss.6(9), 27(1)(d) are scheduled for 2026-11-14; the principal operational provisions represented above are scheduled for 2027-05-14. Recheck current official notices before relying on any date or mapping.
