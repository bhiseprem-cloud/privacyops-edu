# Rules catalogue

This is the deliberately narrow readiness ruleset `dpdp-2025.11-v1`. It contains deterministic engineering checks, not an exhaustive statement of the DPDP Act or Rules. Each saved assessment includes its ruleset version, assessment time, source, status, explanation, evidence references, and human-review flag.

| Rule ID / version | Source | Scheduled effective date used by the engine | Evidence input | Evaluation summary |
|---|---|---|---|---|
| `INV-001` v1 | DPDP Act 2023, section 8(4) | 2027-05-14 | Activity retention period and at least one evidence reference | Before the effective date: `NOT_APPLICABLE` with `FUTURE_EFFECTIVE`. Once effective: missing period or evidence is `INSUFFICIENT_EVIDENCE`; recorded values produce `PASS` as a readiness signal. |
| `NOTICE-001` v1 | DPDP Rules 2025, Rule 3 | 2027-05-14 | Activity purpose and linked notice ID | Before the effective date: `NOT_APPLICABLE` with `FUTURE_EFFECTIVE`. Once effective: missing purpose or notice link is `INSUFFICIENT_EVIDENCE`; a linked version and purpose produce `PASS`, with notice adequacy reserved for review. |
| `CONSENT-001` v1 | DPDP Act 2023, sections 6–7; recordkeeping is classified as a recommended engineering control | 2027-05-14 in this ruleset | Asserted processing ground | Before the ruleset's readiness date: `NOT_APPLICABLE`. Once effective: unassessed ground is `INSUFFICIENT_EVIDENCE`; an explicitly flagged issue is `POTENTIAL_GAP`; any recorded ground is `PASS` only as a documented assertion. The check does not assume consent is required for every activity. |

## Outcome semantics

- `PASS`: the configured record/evidence check is satisfied. It is not a legal compliance finding.
- `POTENTIAL_GAP`: an explicit review condition was recorded and needs investigation.
- `NOT_APPLICABLE`: the requirement is future-effective for the assessment date, or a reviewer has recorded a reason that the scenario is outside the rule's scope.
- `INSUFFICIENT_EVIDENCE`: the available record cannot support a readiness check; absence alone is not proof of a breach.

Every current rule sets `human_review_required` to true. Applicability notes and relevant exemptions need qualified review. Current dates are based on the commencement notification and publication date recorded by MeitY; the one-year tranche includes Act section 6(9), Act section 27(1)(d), and Rule 4, while the principal provisions represented here are in the eighteen-month tranche. Those one-year items are not implemented as separate readiness rules.

## Legal source record

The registry currently links the [DPDP Act, 2023 (India Code)](https://www.indiacode.nic.in/bitstream/123456789/22037/1/a2023-22.pdf), [DPDP Rules, 2025 (MeitY)](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf), and [commencement notification G.S.R. 843(E)](https://egazette.gov.in/WriteReadData/2025/267647.pdf). Rule wording was cross-checked against the [English corrigendum G.S.R. 892(E)](https://www.meity.gov.in/static/uploads/2025/12/3c7ebbae0e5456f493f486e6845df86b.pdf). That corrigendum corrects the text of Rules 1 and 23 and schedule references; it does not alter the commencement schedule represented here. MeitY's current rules index lists the notified Rules and commencement timeline. Source verification date for this repository update: 2026-11-11.

The 2025 Gazette notification is dated 13 November; MeitY's publication index records it on 14 November. Date arithmetic in the application follows the 14 November publication date. Recheck the Gazette and MeitY for later notices before using a date or mapping operationally. Legal interpretation and institution-specific applicability remain outside this prototype.
