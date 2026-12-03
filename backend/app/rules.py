from datetime import date

RULESET_VERSION = "dpdp-2025.11-v1"
ACT_URL = "https://www.indiacode.nic.in/bitstream/123456789/22037/1/a2023-22.pdf"
RULES_URL = "https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf"
COMMENCEMENT_URL = (
    "https://www.meity.gov.in/static/uploads/2025/11/c56ceae6c383460ca69577428d36828b.pdf"
)
VERIFIED = "2026-11-11"
ACT_EFFECTIVE = date(2027, 5, 14)  # Gazette publication recorded by MeitY on 14 Nov 2025
RULES_EFFECTIVE = date(2027, 5, 14)

RULES = [
    {
        "id": "INV-001",
        "version": 1,
        "instrument": "DPDP Act, 2023",
        "provision": "Section 8(4)",
        "source": ACT_URL,
        "effective_from": str(ACT_EFFECTIVE),
        "effective_to": None,
        "source_verification_date": VERIFIED,
        "applicability_conditions": "Readiness evaluation applies to a recorded activity that may process personal data within the Act's scope; a qualified reviewer must confirm scope and exceptions.",
        "evaluation_logic": "Requires a retention_days value and at least one evidence reference after the effective date.",
        "status": "VERIFIED",
        "classification": "STATUTORY_PROVISION_READINESS_SIGNAL",
        "required_evidence": ["retention_days", "evidence"],
        "description": "Engineering review for documented retention and deletion practice. Source obligation is scheduled to commence; this check is a readiness control, not a statement that failure is presently unlawful.",
        "test_cases": [
            "missing retention is insufficient evidence",
            "missing proof is not a legal conclusion",
            "future effective date is explicit",
        ],
    },
    {
        "id": "NOTICE-001",
        "version": 1,
        "instrument": "DPDP Rules, 2025",
        "provision": "Rule 3",
        "source": RULES_URL,
        "effective_from": str(RULES_EFFECTIVE),
        "effective_to": None,
        "source_verification_date": VERIFIED,
        "applicability_conditions": "Readiness evaluation applies where Rule 3 is relevant to the institution's notice and consent flow; a reviewer must confirm scope.",
        "evaluation_logic": "Requires a purpose and linked versioned notice reference after the effective date.",
        "status": "VERIFIED",
        "classification": "STATUTORY_PROVISION_READINESS_SIGNAL",
        "required_evidence": ["notice_id", "purpose"],
        "description": "Readiness check for standalone, purpose-specific privacy notice evidence.",
        "test_cases": [
            "future effective date is explicit",
            "missing linked notice is insufficient evidence",
            "linked notice is a readiness pass",
        ],
    },
    {
        "id": "CONSENT-001",
        "version": 1,
        "instrument": "DPDP Act, 2023",
        "provision": "Sections 6 and 7",
        "source": ACT_URL,
        "effective_from": str(ACT_EFFECTIVE),
        "effective_to": None,
        "source_verification_date": VERIFIED,
        "applicability_conditions": "Recommended recordkeeping control for a potentially in-scope processing activity.",
        "evaluation_logic": "Unassessed ground is insufficient evidence; explicit review flag yields potential gap; other recorded values yield readiness pass.",
        "status": "VERIFIED",
        "classification": "RECOMMENDED_ENGINEERING_CONTROL",
        "required_evidence": ["asserted_ground"],
        "description": "A processing-ground assertion should be recorded. Consent is not presumed to be the only ground; reviewer must verify applicability.",
        "test_cases": [
            "unassessed ground is insufficient evidence",
            "explicit review flag is potential gap",
            "recorded ground is a readiness pass",
        ],
    },
]


def evaluate(activity: dict, as_of: date, notice_id: int | None = None) -> list[dict]:
    out = []
    evidence = activity.get("evidence") or []
    applicability_decision = activity.get("applicability_decision", "IN_SCOPE")
    for rule in RULES:
        effective = date.fromisoformat(rule["effective_from"])
        if as_of < effective:
            status = "NOT_APPLICABLE"
            explanation = f"Scheduled to commence on {effective.isoformat()}; assessed as future-effective on the selected date."
        elif applicability_decision == "NOT_APPLICABLE":
            status = "NOT_APPLICABLE"
            note = activity.get("applicability_note", "")
            explanation = f"A reviewer recorded this scenario as not applicable: {note}. Recheck applicability when facts or law change."
        elif rule["id"] == "INV-001":
            if activity.get("retention_days") is None:
                status, explanation = (
                    "INSUFFICIENT_EVIDENCE",
                    "No retention period was recorded; this is not by itself proof of a legal violation.",
                )
            elif not evidence:
                status, explanation = (
                    "INSUFFICIENT_EVIDENCE",
                    "Retention is recorded but supporting evidence is missing; this is not by itself proof of a legal violation.",
                )
            else:
                status, explanation = (
                    "PASS",
                    "Retention period and at least one evidence reference are recorded for human review.",
                )
        elif rule["id"] == "NOTICE-001":
            if not activity.get("purpose"):
                status, explanation = (
                    "INSUFFICIENT_EVIDENCE",
                    "A purpose is required to assess notice evidence.",
                )
            elif notice_id is None:
                status, explanation = (
                    "INSUFFICIENT_EVIDENCE",
                    "No versioned notice is linked to this assessment.",
                )
            else:
                status, explanation = (
                    "PASS",
                    "A versioned notice reference and purpose are present; content adequacy still requires human review.",
                )
        else:
            ground = activity.get("asserted_ground", "UNASSESSED")
            if not ground or ground == "UNASSESSED":
                status, explanation = (
                    "INSUFFICIENT_EVIDENCE",
                    "Processing ground is unassessed; consent is not assumed to be the only possible ground.",
                )
            elif ground == "OTHER_REQUIRES_REVIEW":
                status, explanation = (
                    "POTENTIAL_GAP",
                    "The asserted ground is explicitly flagged for legal review; this is not a legal conclusion.",
                )
            else:
                status, explanation = (
                    "PASS",
                    f"An asserted ground ({ground}) is recorded; legal applicability requires human review.",
                )
        out.append(
            {
                "rule_id": rule["id"],
                "rule_version": rule["version"],
                "ruleset_version": RULESET_VERSION,
                "status": status,
                "provision": rule["provision"],
                "source": rule["source"],
                "effective_from": rule["effective_from"],
                "applicability_reason": "FUTURE_EFFECTIVE"
                if as_of < effective
                else "SCENARIO_NOT_APPLICABLE"
                if applicability_decision == "NOT_APPLICABLE"
                else "IN_SCOPE_FOR_READINESS_CHECK",
                "source_verified": VERIFIED,
                "explanation": explanation,
                "evidence_refs": evidence,
                "human_review_required": True,
            }
        )
    return out
