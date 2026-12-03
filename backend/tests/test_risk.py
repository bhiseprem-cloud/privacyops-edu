from types import SimpleNamespace

import pytest

from app.risk import METHODOLOGY_VERSION, score_activity, validate_inputs


def activity(**changes):
    values = {
        "data_categories": ["name", "contact details"],
        "includes_children_data": False,
        "recipients": ["LMS vendor"],
        "retention_days": 180,
    }
    values.update(changes)
    return SimpleNamespace(**values)


def test_score_is_explainable_bounded_and_versioned():
    result = score_activity(activity(), {})
    assert result["methodology_version"] == METHODOLOGY_VERSION
    assert 0 <= result["score"] <= 100
    assert result["category"] in {"LOW", "MODERATE", "HIGH", "CRITICAL"}
    assert sum(item["weight_percent"] for item in result["factors"]) == 100
    assert round(sum(item["contribution_points"] for item in result["factors"])) == result["score"]
    assert result["confidence"] == "LOW"
    assert result["limitations"]
    assert all(item["explanation"] for item in result["factors"])


def test_children_and_sensitive_categories_increase_sensitivity_contribution():
    standard = score_activity(activity(), {})
    sensitive = score_activity(activity(data_categories=["health"], includes_children_data=True), {})
    assert sensitive["factors"][0]["rating_0_to_5"] == 5
    assert sensitive["factors"][0]["contribution_points"] > standard["factors"][0]["contribution_points"]


def test_recorded_safeguards_reduce_risk_contribution():
    baseline = score_activity(activity(), {})
    controls = score_activity(activity(), {
        "access_control_maturity": 5,
        "encrypted_at_rest": True,
        "sharing_arrangement_risk": 0,
        "incident_history": 0,
        "affected_individuals": 25,
    })
    assert controls["score"] < baseline["score"]
    assert controls["confidence"] == "HIGH"


@pytest.mark.parametrize("inputs", [
    {"access_control_maturity": 6},
    {"incident_history": -1},
    {"affected_individuals": -5},
    {"encrypted_at_rest": "yes"},
    {"unexpected": 1},
])
def test_invalid_inputs_are_rejected(inputs):
    with pytest.raises(ValueError):
        validate_inputs(inputs)
