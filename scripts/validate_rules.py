"""Check ruleset structure and deterministic date-boundary behavior."""

from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.rules import RULES, RULESET_VERSION, evaluate  # noqa: E402


def main() -> None:
    required = {
        "id",
        "version",
        "instrument",
        "provision",
        "source",
        "effective_from",
        "source_verification_date",
        "applicability_conditions",
        "evaluation_logic",
        "required_evidence",
        "description",
        "test_cases",
        "status",
    }
    ids = [rule["id"] for rule in RULES]
    assert len(ids) == len(set(ids)), "Rule IDs must be unique"
    for rule in RULES:
        missing = required - rule.keys()
        assert not missing, f"{rule.get('id', 'unknown')} missing: {sorted(missing)}"
        assert rule["source"].startswith("https://"), f"Invalid source for {rule['id']}"
        date.fromisoformat(rule["effective_from"])
        date.fromisoformat(rule["source_verification_date"])

    sample = {
        "purpose": "Synthetic course administration",
        "retention_days": None,
        "evidence": [],
        "asserted_ground": "UNASSESSED",
    }
    for when in (date(2026, 11, 11), date(2027, 5, 14), date(2028, 1, 1)):
        first = evaluate(sample, when)
        second = evaluate(sample, when)
        assert first == second, f"Non-deterministic output for {when}"
        assert all(item["ruleset_version"] == RULESET_VERSION for item in first)
        assert all(item["human_review_required"] for item in first)
    print(
        f"Validated {len(RULES)} unique rules in {RULESET_VERSION}; "
        "date-boundary output is deterministic."
    )


if __name__ == "__main__":
    main()
