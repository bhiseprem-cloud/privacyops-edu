from starlette.requests import Request
from fastapi import HTTPException
from pydantic import ValidationError
from app.db import SessionLocal
from app.main import ActivityIn, DataFlowIn, app, csv_safe, health
from app.security import current_user
from app.rules import RULES


def test_health_endpoint_queries_database():
    with SessionLocal() as db:
        assert health(db)["status"] == "ok"


def test_anonymous_session_is_rejected():
    request = Request(
        {
            "type": "http",
            "headers": [],
            "method": "GET",
            "path": "/",
            "query_string": b"",
            "server": ("test", 80),
            "client": ("127.0.0.1", 1234),
            "scheme": "http",
            "root_path": "",
            "http_version": "1.1",
        }
    )
    with SessionLocal() as db:
        try:
            current_user(request, db)
        except HTTPException as exc:
            assert exc.status_code == 401
        else:
            raise AssertionError("Anonymous caller was accepted")


def test_openapi_contains_expected_routes_and_verified_sources():
    paths = app.openapi()["paths"]
    assert "/api/activities" in paths and "/api/assessments" in paths
    assert "/api/risks/methodology" in paths and "/api/risks/assessments" in paths
    assert "/api/data-flows" in paths and "/api/data-flows/{flow_id}" in paths
    assert "/api/remediation/tasks" in paths
    assert "/api/remediation/tasks/{task_id}/review" in paths
    assert RULES and all(rule["source"].startswith("https://") for rule in RULES)
    assert all(rule["source_verification_date"] and rule["test_cases"] for rule in RULES)


def test_csv_export_escapes_spreadsheet_formulas():
    assert csv_safe('=HYPERLINK("https://example.test")').startswith("'=")
    assert csv_safe("safe value") == "safe value"


def test_not_applicable_activity_requires_reviewer_rationale():
    fields = {
        "name": "Synthetic scenario",
        "purpose": "Course registration",
        "applicability_decision": "NOT_APPLICABLE",
    }
    try:
        ActivityIn(**fields)
    except ValidationError:
        pass
    else:
        raise AssertionError("Not-applicable activity without rationale was accepted")

    activity = ActivityIn(**{**fields, "applicability_note": "Outside reviewed scope"})
    assert activity.applicability_decision == "NOT_APPLICABLE"


def test_data_flow_requires_distinct_source_and_destination():
    fields = {"source_system_id": 1, "destination_system_id": 1}
    try:
        DataFlowIn(**fields)
    except ValidationError:
        pass
    else:
        raise AssertionError("Self-directed data flow was accepted")
