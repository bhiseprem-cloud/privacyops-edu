from datetime import date
from app.rules import RULESET_VERSION, evaluate


def sample():
    return {
        "retention_days": 180,
        "evidence": ["policy://retention-v1"],
        "purpose": "course registration",
        "asserted_ground": "CONSENT",
    }


def test_repeat_evaluation_is_deterministic():
    assert evaluate(sample(), date(2028, 1, 1), 1) == evaluate(sample(), date(2028, 1, 1), 1)


def test_future_requirements_are_not_applicable_yet():
    assert all(
        row["status"] == "NOT_APPLICABLE" for row in evaluate(sample(), date(2026, 11, 2), 1)
    )


def test_effective_date_boundary_uses_publication_anniversary():
    before = evaluate(sample(), date(2027, 5, 13), 1)
    on_date = evaluate(sample(), date(2027, 5, 14), 1)
    assert all(row["applicability_reason"] == "FUTURE_EFFECTIVE" for row in before)
    assert all(row["applicability_reason"] == "IN_SCOPE_FOR_READINESS_CHECK" for row in on_date)


def test_missing_evidence_is_not_treated_as_violation():
    activity = sample()
    activity["evidence"] = []
    result = next(r for r in evaluate(activity, date(2028, 1, 1)) if r["rule_id"] == "INV-001")
    assert (
        result["status"] == "INSUFFICIENT_EVIDENCE"
        and "not by itself proof" in result["explanation"]
    )


def test_assessment_records_version_and_evidence():
    result = evaluate(sample(), date(2028, 1, 1))[0]
    assert result["ruleset_version"] == RULESET_VERSION and result["evidence_refs"] == [
        "policy://retention-v1"
    ]


def test_explicit_review_flag_emits_potential_gap():
    activity = sample()
    activity["asserted_ground"] = "OTHER_REQUIRES_REVIEW"
    result = next(r for r in evaluate(activity, date(2028, 1, 1)) if r["rule_id"] == "CONSENT-001")
    assert result["status"] == "POTENTIAL_GAP"


def test_scenario_not_applicable_is_distinct_from_future_effective():
    activity = sample()
    activity["applicability_decision"] = "NOT_APPLICABLE"
    activity["applicability_note"] = "Synthetic scenario is outside the reviewed scope."
    results = evaluate(activity, date(2028, 1, 1))
    assert all(row["status"] == "NOT_APPLICABLE" for row in results)
    assert all(row["applicability_reason"] == "SCENARIO_NOT_APPLICABLE" for row in results)
