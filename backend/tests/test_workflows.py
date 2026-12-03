import json
import io
from datetime import date
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.db import Base
from app.main import (
    ConsentIn,
    RightsIn,
    RightsUpdate,
    consent_event,
    consent_state,
    create_rights,
    update_rights,
)
from app.models import ConsentEvent, User
from app.security import require_roles
from fastapi import HTTPException


def test_consent_withdrawal_preserves_history_and_updates_state():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        officer = User(
            email="privacy@example.test",
            display_name="Privacy Officer",
            password_hash="unused",
            role="privacy_officer",
        )
        db.add(officer)
        db.commit()
        consent_event(
            ConsentIn(subject_ref="SYNTH-001", purpose="course registration", event="GRANT"),
            db,
            officer,
        )
        consent_event(
            ConsentIn(subject_ref="SYNTH-001", purpose="course registration", event="WITHDRAW"),
            db,
            officer,
        )
        state = consent_state("SYNTH-001", db, officer)
        events = db.scalars(select(ConsentEvent).order_by(ConsentEvent.id)).all()
        assert len(events) == 2 and [event.event for event in events] == ["GRANT", "WITHDRAW"]
        assert state["purposes"]["course registration"]["effective"] is False
    engine.dispose()


def test_rights_request_update_appends_history_and_checks_roles():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        officer = User(
            email="records@example.test",
            display_name="Records Officer",
            password_hash="unused",
            role="records_officer",
        )
        db.add(officer)
        db.commit()
        request = create_rights(
            RightsIn(subject_ref="SYNTH-002", request_type="ACCESS", details="Synthetic"),
            db,
            officer,
        )
        updated = update_rights(
            request.id,
            RightsUpdate(
                status="IN_PROGRESS", assigned_to="Records team", deadline=date(2027, 1, 1)
            ),
            db,
            officer,
        )
        assert updated.status == "IN_PROGRESS" and updated.assigned_to == "Records team"
        assert len(updated.history) == 2
        try:
            require_roles("administrator")(User(role="reviewer"))
        except HTTPException as exc:
            assert exc.status_code == 403
        else:
            raise AssertionError("Reviewer was granted administrator access")
    engine.dispose()


def test_ai_rejects_unsupported_evidence_quotes(monkeypatch):
    from app.ai import analyze_document

    text = "Purpose: manage student course registration."
    response_json = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {
                            "summary": "candidate span",
                            "evidence": [
                                {"quote": text, "label": "notice"},
                                {"quote": "invented quotation", "label": "retention"},
                            ],
                        }
                    )
                }
            }
        ]
    }
    monkeypatch.setenv("AI_PROVIDER", "openai_compatible")
    monkeypatch.setenv("AI_API_KEY", "test-key")
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda *args, **kwargs: io.BytesIO(json.dumps(response_json).encode()),
    )
    result = analyze_document(text)
    assert len(result["evidence"]) == 1
    assert result["rejected_evidence_count"] == 1
