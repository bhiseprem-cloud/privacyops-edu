import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import User
from app.security import hash_password


@pytest.fixture
def clients():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)

    def override_get_db():
        with Session(engine, expire_on_commit=False) as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    with Session(engine) as db:
        db.add_all(
            [
                User(
                    email="admin@test.example",
                    display_name="Test Administrator",
                    password_hash=hash_password("test-only-password"),
                    role="administrator",
                ),
                User(
                    email="reviewer@test.example",
                    display_name="Test Reviewer",
                    password_hash=hash_password("test-only-password"),
                    role="reviewer",
                ),
                User(
                    email="principal@test.example",
                    display_name="Test Principal",
                    password_hash=hash_password("test-only-password"),
                    role="data_principal",
                ),
                User(
                    email="records@test.example",
                    display_name="Test Records Officer",
                    password_hash=hash_password("test-only-password"),
                    role="records_officer",
                ),
            ]
        )
        db.commit()

    try:
        yield (
            TestClient(app),
            TestClient(app),
            TestClient(app),
            TestClient(app),
        )
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def sign_in(client: TestClient, email: str):
    response = client.post(
        "/api/auth/login", json={"email": email, "password": "test-only-password"}
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_authenticated_end_to_end_workflows_and_exports(clients):
    admin, reviewer, principal, records = clients
    assert admin.get("/api/activities").status_code == 401


    invalid_login = admin.post(
        "/api/auth/login", json={"email": "admin@test.example", "password": "wrong"}
    )
    assert invalid_login.status_code == 401
    sign_in(admin, "admin@test.example")

    system_response = admin.post(
        "/api/systems",
        json={"name": "Course platform", "description": "Synthetic system", "owner": "Registrar"},
    )
    assert system_response.status_code == 201, system_response.text
    system_id = system_response.json()["id"]

    activity_response = admin.post(
        "/api/activities",
        json={
            "name": "Course enrollment",
            "system_id": system_id,
            "purpose": "Enable course choices",
            "data_categories": ["synthetic student identifier"],
            "asserted_ground": "CONSENT",
            "applicability_decision": "IN_SCOPE",
            "owner": "Registrar",
            "recipients": ["Course platform"],
            "retention_days": 365,
            "evidence": ["policy://retention-v1"],
        },
    )
    assert activity_response.status_code == 201, activity_response.text
    activity_id = activity_response.json()["id"]
    listed_activity = admin.get("/api/activities").json()[0]
    assert listed_activity["id"] == activity_id
    assert listed_activity["system"]["name"] == "Course platform"

    bad_activity = admin.post(
        "/api/activities",
        json={
            "name": "Out of scope example",
            "purpose": "Synthetic test",
            "applicability_decision": "NOT_APPLICABLE",
        },
    )
    assert bad_activity.status_code == 422
    good_activity = admin.post(
        "/api/activities",
        json={
            "name": "Out of scope example",
            "purpose": "Synthetic test",
            "applicability_decision": "NOT_APPLICABLE",
            "applicability_note": "Reviewed scenario is outside the test scope.",
        },
    )
    assert good_activity.status_code == 201

    notice_response = admin.post(
        "/api/notices",
        json={
            "title": "Course notice",
            "version": "1.0",
            "purpose": "Course enrollment",
            "body": "Synthetic notice text.",
        },
    )
    assert notice_response.status_code == 201, notice_response.text
    notice_id = notice_response.json()["id"]
    duplicate_notice = admin.post(
        "/api/notices",
        json={
            "title": "Course notice",
            "version": "1.0",
            "purpose": "Course enrollment",
            "body": "Duplicate version.",
        },
    )
    assert duplicate_notice.status_code == 409

    for event in ("GRANT", "WITHDRAW"):
        response = admin.post(
            "/api/consent-events",
            json={
                "subject_ref": "SYNTH-HTTP-001",
                "purpose": "Course enrollment",
                "event": event,
                "notice_id": notice_id,
            },
        )
        assert response.status_code == 201, response.text
    state = admin.get("/api/consent-state/SYNTH-HTTP-001")
    assert state.status_code == 200
    assert state.json()["purposes"]["Course enrollment"]["effective"] is False
    assert [event["event"] for event in state.json()["history"]] == ["GRANT", "WITHDRAW"]

    rights_response = admin.post(
        "/api/rights-requests",
        json={
            "subject_ref": "SYNTH-HTTP-001",
            "request_type": "ACCESS",
            "details": "Synthetic access request",
        },
    )
    assert rights_response.status_code == 201, rights_response.text
    request_id = rights_response.json()["id"]
    update_response = admin.patch(
        f"/api/rights-requests/{request_id}",
        json={"status": "IN_PROGRESS", "assigned_to": "Records team", "deadline": "2027-06-01"},
    )
    assert update_response.status_code == 200, update_response.text
    assert len(update_response.json()["history"]) == 2

    assessment_response = admin.post(
        "/api/assessments",
        json={"activity_id": activity_id, "notice_id": notice_id, "as_of": "2028-01-01"},
    )
    assert assessment_response.status_code == 201, assessment_response.text
    statuses = {item["status"] for item in assessment_response.json()["results"]}
    assert statuses == {"PASS"}
    assert len(admin.get("/api/assessments").json()) == 1
    assert len(admin.get("/api/audit-events").json()) >= 8
    csv_response = admin.get("/api/reports/inventory.csv")
    assert csv_response.status_code == 200
    assert "Course enrollment" in csv_response.text
    dashboard = admin.get("/api/dashboard").json()
    assert dashboard["activities"] == 2
    assert dashboard["activities_with_retention"] == 1
    assert dashboard["consent"] == {"ACTIVE": 0, "WITHDRAWN": 1}
    assert dashboard["findings_by_outcome"]["PASS"] == 3
    assert dashboard["findings_requiring_review"] == 3
    assert dashboard["recent_audit_events"]
    assert dashboard["assessment_date"]
    assert admin.get("/api/health").json()["status"] == "ok"

    review_user = sign_in(reviewer, "reviewer@test.example")
    assert review_user["role"] == "reviewer"
    assert reviewer.get("/api/systems").status_code == 403
    assert reviewer.get("/api/notices").status_code == 403
    assert reviewer.get("/api/consent-events").status_code == 403
    assert (
        reviewer.post(
            "/api/activities",
            json={"name": "Rejected creation", "purpose": "Reviewer should be read-only"},
        ).status_code
        == 403
    )
    assert reviewer.post("/api/assessments", json={"activity_id": activity_id}).status_code == 201

    principal_user = sign_in(principal, "principal@test.example")
    assert principal_user["role"] == "data_principal"
    assert principal.get("/api/dashboard").json()["recent_audit_events"] == []
    assert principal.get("/api/activities").status_code == 403
    assert principal.get("/api/systems").status_code == 403
    assert principal.get("/api/notices").status_code == 200
    own_request = principal.post(
        "/api/rights-requests",
        json={"subject_ref": "SYNTH-OWN-001", "request_type": "ACCESS"},
    )
    assert own_request.status_code == 201
    assert len(principal.get("/api/rights-requests").json()) == 1
    assert (
        admin.get(f"/api/assessments/{assessment_response.json()['id']}/report").status_code == 200
    )
    assert (
        principal.get(f"/api/assessments/{assessment_response.json()['id']}/report").status_code
        == 403
    )

    records_user = sign_in(records, "records@test.example")
    assert records_user["role"] == "records_officer"
    assert records.get("/api/systems").status_code == 200
    assert records.get("/api/notices").status_code == 200
    assert records.get("/api/consent-events").status_code == 200
    assert records.get("/api/assessments").status_code == 403

    assert admin.post("/api/auth/logout").status_code == 200
    assert admin.get("/api/activities").status_code == 401


def test_remediation_requires_evidence_and_separate_human_approval(clients):
    admin, reviewer, principal, records = clients
    sign_in(admin, "admin@test.example")
    sign_in(reviewer, "reviewer@test.example")
    sign_in(principal, "principal@test.example")
    sign_in(records, "records@test.example")

    created = admin.post("/api/remediation/tasks", json={
        "title": "Review sample retention configuration",
        "description": "Confirm the synthetic retention rule and record the evidence.",
        "assignee": "records@test.example",
        "due_date": "2027-06-01",
        "priority": "HIGH",
    })
    assert created.status_code == 201, created.text
    task_id = created.json()["id"]
    assert created.json()["status"] == "ASSIGNED"
    assert principal.get("/api/remediation/tasks").status_code == 403
    assert records.patch(f"/api/remediation/tasks/{task_id}", json={"status": "IN_PROGRESS"}).status_code == 200

    missing_evidence = records.patch(
        f"/api/remediation/tasks/{task_id}", json={"status": "PENDING_REVIEW"}
    )
    assert missing_evidence.status_code == 409
    upload = records.post(
        f"/api/remediation/tasks/{task_id}/evidence",
        files={"file": ("synthetic-review.txt", b"Synthetic control review completed.", "text/plain")},
    )
    assert upload.status_code == 201, upload.text
    evidence_id = upload.json()["id"]
    assert records.patch(
        f"/api/remediation/tasks/{task_id}", json={"status": "PENDING_REVIEW"}
    ).status_code == 200

    self_approval = admin.post(
        f"/api/remediation/tasks/{task_id}/review",
        json={"decision": "APPROVE", "comment": "I created this task."},
    )
    assert self_approval.status_code == 403
    approval = reviewer.post(
        f"/api/remediation/tasks/{task_id}/review",
        json={"decision": "APPROVE", "comment": "Evidence reviewed and accepted."},
    )
    assert approval.status_code == 200, approval.text
    assert approval.json()["status"] == "APPROVED"
    assert admin.patch(
        f"/api/remediation/tasks/{task_id}/details",
        json={"assignee": "records@test.example", "priority": "HIGH", "comment": "Late edit"},
    ).status_code == 409
    closed = records.patch(f"/api/remediation/tasks/{task_id}", json={"status": "CLOSED"})
    assert closed.status_code == 200, closed.text
    assert closed.json()["status"] == "CLOSED"

    saved = admin.get("/api/remediation/tasks").json()[0]
    assert saved["evidence_count"] == 1
    assert saved["history"][-1]["to_status"] == "CLOSED"
    evidence = reviewer.get(f"/api/remediation/evidence/{evidence_id}")
    assert evidence.status_code == 200
    assert evidence.json()["extracted_text"] == "Synthetic control review completed."


def test_potential_assessment_gap_generates_idempotent_remediation_task(clients):
    admin, reviewer, _, _ = clients
    sign_in(admin, "admin@test.example")
    sign_in(reviewer, "reviewer@test.example")
    activity = admin.post("/api/activities", json={
        "name": "Synthetic review required case",
        "purpose": "Synthetic testing",
        "asserted_ground": "OTHER_REQUIRES_REVIEW",
        "applicability_decision": "IN_SCOPE",
    })
    assert activity.status_code == 201, activity.text
    assessment = admin.post("/api/assessments", json={
        "activity_id": activity.json()["id"], "as_of": "2028-01-01",
    })
    assert assessment.status_code == 201, assessment.text
    gaps = [finding for finding in assessment.json()["results"] if finding["status"] == "POTENTIAL_GAP"]
    assert len(gaps) == 1

    generated = admin.post(f"/api/remediation/tasks/from-assessment/{assessment.json()['id']}")
    assert generated.status_code == 201, generated.text
    assert len(generated.json()) == 1
    assert generated.json()[0]["rule_id"] == gaps[0]["rule_id"]
    repeated = admin.post(f"/api/remediation/tasks/from-assessment/{assessment.json()['id']}")
    assert repeated.status_code == 201
    assert repeated.json() == []
    assert reviewer.post(f"/api/remediation/tasks/from-assessment/{assessment.json()['id']}").status_code == 403


def test_data_flow_crud_is_authorized_and_reports_incomplete_metadata(clients):
    admin, reviewer, _, records = clients
    sign_in(admin, "admin@test.example")
    sign_in(reviewer, "reviewer@test.example")
    sign_in(records, "records@test.example")
    source = admin.post("/api/systems", json={"name": "Synthetic Source", "owner": "Registrar"})
    destination = admin.post("/api/systems", json={"name": "Synthetic Service", "owner": "IT"})
    assert source.status_code == destination.status_code == 201

    created = admin.post("/api/data-flows", json={
        "source_system_id": source.json()["id"],
        "destination_system_id": destination.json()["id"],
        "data_categories": [],
        "purpose": "",
        "recipient": "Synthetic service",
        "safeguards": "",
        "is_external": True,
    })
    assert created.status_code == 201, created.text
    flow_id = created.json()["id"]
    assert created.json()["is_external"] is True
    assert created.json()["missing_fields"] == ["data_categories", "purpose", "safeguards"]
    assert reviewer.get("/api/data-flows").status_code == 200
    assert reviewer.put(f"/api/data-flows/{flow_id}", json={
        "source_system_id": source.json()["id"],
        "destination_system_id": destination.json()["id"],
    }).status_code == 403
    updated = records.put(f"/api/data-flows/{flow_id}", json={
        "source_system_id": source.json()["id"],
        "destination_system_id": destination.json()["id"],
        "data_categories": ["synthetic student identifier"],
        "purpose": "Course access",
        "recipient": "Synthetic provider",
        "safeguards": "Restricted test access",
        "is_external": True,
    })
    assert updated.status_code == 200, updated.text
    assert updated.json()["is_complete"] is True
    assert records.delete(f"/api/data-flows/{flow_id}").status_code == 204
    assert admin.get("/api/data-flows").json() == []


def test_document_review_offline_and_api_documentation(clients):
    admin, _, _, _ = clients
    sign_in(admin, "admin@test.example")
    result = admin.post(
        "/api/documents/analyze",
        json={"text": "Purpose: support course enrollment. Retain records for 365 days."},
    )
    assert result.status_code == 200, result.text
    payload = result.json()
    assert payload["provider"] == "mock"
    assert payload["status"] == "REVIEW_REQUIRED"
    assert payload["evidence"]
    assert admin.get("/api/rules").status_code == 200
    assert admin.get("/openapi.json").status_code == 200


def test_loopback_origins_support_credentialed_browser_requests(clients):
    admin, _, _, _ = clients
    for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        response = admin.options(
            "/api/auth/login",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin
        assert response.headers["access-control-allow-credentials"] == "true"


def test_expanded_inventory_and_consent_propagation_lifecycle(clients):
    admin, reviewer, _, _ = clients
    sign_in(admin, "admin@test.example")
    activity = admin.post(
        "/api/activities",
        json={
            "name": "Synthetic attendance flow",
            "purpose": "Manage attendance",
            "data_categories": ["attendance record"],
            "data_subject_groups": ["students", "staff"],
            "collection_sources": ["classroom register"],
            "recipients": ["Campus SIS", "Notification vendor"],
            "transfer_locations": ["India"],
            "retention_days": 120,
            "retention_trigger": "End of academic year",
            "deletion_method": "Scheduled purge with verification",
            "includes_children_data": True,
        },
    )
    assert activity.status_code == 201, activity.text
    stored = admin.get("/api/activities").json()[0]
    assert stored["data_subject_groups"] == ["students", "staff"]
    assert stored["collection_sources"] == ["classroom register"]
    assert stored["includes_children_data"] is True
    export = admin.get("/api/reports/inventory.csv")
    assert "transfer_locations" in export.text.splitlines()[0]
    assert "Scheduled purge with verification" in export.text

    event = admin.post(
        "/api/consent-events",
        json={
            "subject_ref": "SYNTH-PROP-001",
            "purpose": "Manage attendance",
            "event": "WITHDRAW",
        },
    )
    assert event.status_code == 201, event.text
    event_id = event.json()["id"]
    assert event.json()["propagation_status"] == "PENDING"
    records = next(row for row in admin.get("/api/consent-events").json() if row["id"] == event_id)
    assert {row["target"] for row in records["propagations"]} == {
        "Campus SIS",
        "Notification vendor",
    }
    first, second = records["propagations"]
    sign_in(reviewer, "reviewer@test.example")
    assert (
        reviewer.patch(
            f"/api/consent-propagations/{first['id']}",
            json={"status": "SUCCEEDED", "note": "Unauthorized reviewer update"},
        ).status_code
        == 403
    )
    failed = admin.patch(
        f"/api/consent-propagations/{first['id']}",
        json={"status": "FAILED", "note": "Synthetic endpoint timeout"},
    )
    assert failed.status_code == 200
    assert failed.json()["event_status"] == "PENDING"
    done = admin.patch(
        f"/api/consent-propagations/{second['id']}",
        json={"status": "SUCCEEDED", "note": "Synthetic delivery completed"},
    )
    assert done.json()["event_status"] == "PARTIAL"
    retry = admin.patch(
        f"/api/consent-propagations/{first['id']}",
        json={"status": "SUCCEEDED", "note": "Synthetic retry completed"},
    )
    assert retry.json()["event_status"] == "COMPLETED"
    state = admin.get("/api/consent-state/SYNTH-PROP-001").json()
    assert state["purposes"]["Manage attendance"]["propagation_status"] == "COMPLETED"


def test_rights_request_actions_enforce_verification_and_leave_history(clients):
    admin, reviewer, principal, _ = clients
    sign_in(admin, "admin@test.example")
    created = admin.post(
        "/api/rights-requests",
        json={"subject_ref": "SYNTH-RIGHTS-009", "request_type": "ACCESS"},
    )
    request_id = created.json()["id"]
    premature = admin.post(
        f"/api/rights-requests/{request_id}/actions",
        json={"action": "DECISION", "note": "Synthetic decision", "value": "Resolved"},
    )
    assert premature.status_code == 409
    assign = admin.post(
        f"/api/rights-requests/{request_id}/actions",
        json={"action": "ASSIGN", "note": "Assigned to records team", "value": "Records team"},
    )
    assert assign.json()["assigned_to"] == "Records team"
    verification = admin.post(
        f"/api/rights-requests/{request_id}/actions",
        json={
            "action": "VERIFY",
            "note": "Synthetic identity check completed",
            "value": "VERIFIED",
        },
    )
    assert verification.json()["verification_status"] == "VERIFIED"
    exception = admin.post(
        f"/api/rights-requests/{request_id}/actions",
        json={
            "action": "EXCEPTION",
            "note": "Synthetic exception recorded",
            "value": "Requires manual source-system search",
        },
    )
    assert exception.json()["exception_reason"] == "Requires manual source-system search"
    principal_client = principal
    sign_in(principal_client, "principal@test.example")
    denied = principal_client.post(
        f"/api/rights-requests/{request_id}/actions",
        json={"action": "NOTE", "note": "Should not be able to alter another request"},
    )
    assert denied.status_code == 403
    decision = admin.post(
        f"/api/rights-requests/{request_id}/actions",
        json={
            "action": "DECISION",
            "note": "Synthetic request fulfilled",
            "value": "Records exported for review",
        },
    )
    assert decision.json()["status"] == "RESOLVED"
    request_view = next(
        row for row in admin.get("/api/rights-requests").json() if row["id"] == request_id
    )
    assert [action["action"] for action in request_view["actions"]] == [
        "RECEIVED",
        "ASSIGN",
        "VERIFY",
        "EXCEPTION",
        "DECISION",
    ]
    assert len(request_view["history"]) == 5
    sign_in(reviewer, "reviewer@test.example")
    assert (
        reviewer.post(
            f"/api/rights-requests/{request_id}/actions",
            json={"action": "NOTE", "note": "Review note"},
        ).status_code
        == 201
    )


def test_document_upload_review_and_deletion_are_role_checked(clients):
    admin, reviewer, principal, _ = clients
    anonymous_upload = admin.post(
        "/api/documents/upload",
        files={"file": ("notice.txt", b"Purpose: test.", "text/plain")},
    )
    assert anonymous_upload.status_code == 401
    sign_in(admin, "admin@test.example")
    content = b"Purpose: manage synthetic course registration. Retain records for 90 days."
    uploaded = admin.post(
        "/api/documents/upload",
        files={"file": ("../synthetic-notice.txt", content, "text/plain")},
    )
    assert uploaded.status_code == 201, uploaded.text
    record = uploaded.json()
    assert record["filename"] == "synthetic-notice.txt"
    assert record["review_status"] == "PENDING"
    assert {item["label"] for item in record["extraction"]["evidence"]} == {"notice", "retention"}
    document_id = record["id"]
    detail = admin.get(f"/api/documents/{document_id}").json()
    assert detail["extracted_text"] == content.decode()

    reviewer_user = sign_in(reviewer, "reviewer@test.example")
    assert reviewer.get(f"/api/documents/{document_id}").status_code == 200
    candidates = detail["extraction"]["evidence"]
    invalid = reviewer.patch(
        f"/api/documents/{document_id}/review",
        json={
            "review_status": "ACCEPTED",
            "corrections": [
                {
                    "evidence_index": 0,
                    "decision": "EDIT",
                    "corrected_quote": "invented quote",
                    "corrected_label": "notice",
                }
            ],
        },
    )
    assert invalid.status_code == 422
    corrected_quote = candidates[0]["quote"]
    reviewed = reviewer.patch(
        f"/api/documents/{document_id}/review",
        json={
            "review_status": "ACCEPTED",
            "corrections": [
                {
                    "evidence_index": 0,
                    "decision": "EDIT",
                    "corrected_quote": corrected_quote,
                    "corrected_label": "notice",
                    "note": "Verified source span",
                },
                {
                    "evidence_index": 1,
                    "decision": "REJECT",
                    "note": "Not relevant to the notice field",
                },
            ],
            "review_note": "Synthetic human review recorded",
        },
    )
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()["review_status"] == "ACCEPTED"
    assert reviewed.json()["reviewed_by"] == reviewer_user["email"]
    assert len(reviewed.json()["corrections"]) == 2
    assert reviewer.delete(f"/api/documents/{document_id}").status_code == 403

    principal_user = sign_in(principal, "principal@test.example")
    assert principal_user["role"] == "data_principal"
    assert principal.get("/api/documents").status_code == 403
    assert admin.delete(f"/api/documents/{document_id}").status_code == 204
    assert admin.get(f"/api/documents/{document_id}").status_code == 404


def test_document_upload_rejects_mismatched_file_type(clients):
    admin, _, _, _ = clients
    sign_in(admin, "admin@test.example")
    response = admin.post(
        "/api/documents/upload",
        files={"file": ("fake.pdf", b"not a PDF", "application/pdf")},
    )
    assert response.status_code == 422
