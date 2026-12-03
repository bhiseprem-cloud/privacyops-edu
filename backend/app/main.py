import os
import csv
import hashlib
import io
from datetime import date, datetime, timezone
from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from .db import get_db
from .models import (
    Activity,
    Assessment,
    AuditEvent,
    ConsentEvent,
    ConsentPropagation,
    DataFlowEdge,
    Notice,
    RequestAction,
    RiskAssessment,
    RemediationEvidence,
    RemediationTask,
    ReviewedDocument,
    RightsRequest,
    System,
    User,
)
from .security import current_user, hash_password, login_user, require_roles, verify_password
from .rules import RULESET_VERSION, evaluate
from .ai import EVIDENCE_LABELS, analyze_document
from .document_ingest import MAX_FILE_BYTES, extract_text
from .risk import METHODOLOGY_VERSION, score_activity, validate_inputs


app = FastAPI(
    title="PrivacyOps Edu",
    version="0.1.0",
    description="Evidence-grounded DPDP readiness workflows; not legal advice or certification.",
)
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Login(BaseModel):
    email: str
    password: str


class SystemIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=5000)
    owner: str = Field(default="Unassigned", max_length=160)


class DataFlowIn(BaseModel):
    source_system_id: int = Field(gt=0)
    destination_system_id: int = Field(gt=0)
    activity_id: int | None = Field(default=None, gt=0)
    data_categories: list[str] = Field(default_factory=list, max_length=100)
    purpose: str = Field(default="", max_length=2000)
    recipient: str = Field(default="", max_length=180)
    safeguards: str = Field(default="", max_length=2000)
    is_external: bool = False

    @model_validator(mode="after")
    def require_distinct_systems(self):
        if self.source_system_id == self.destination_system_id:
            raise ValueError("Source and destination systems must be different")
        return self


class ActivityIn(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    system_id: int | None = None
    purpose: str = Field(min_length=1, max_length=2000)
    data_categories: list[str] = Field(default_factory=list, max_length=100)
    data_subject_groups: list[str] = Field(default_factory=list, max_length=50)
    collection_sources: list[str] = Field(default_factory=list, max_length=50)
    asserted_ground: str = "UNASSESSED"
    applicability_decision: str = Field(
        default="NOT_REVIEWED", pattern="^(NOT_REVIEWED|IN_SCOPE|NOT_APPLICABLE)$"
    )
    applicability_note: str = Field(default="", max_length=1000)
    owner: str = Field(default="Unassigned", max_length=160)
    recipients: list[str] = Field(default_factory=list, max_length=100)
    transfer_locations: list[str] = Field(default_factory=list, max_length=50)
    retention_days: int | None = Field(default=None, ge=0)
    retention_trigger: str = Field(default="", max_length=1000)
    deletion_method: str = Field(default="", max_length=1000)
    includes_children_data: bool = False
    review_date: date | None = None
    evidence: list[str] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def require_not_applicable_reason(self):
        if self.applicability_decision == "NOT_APPLICABLE" and not self.applicability_note.strip():
            raise ValueError(
                "A reviewer rationale is required when applicability is NOT_APPLICABLE"
            )
        return self


class NoticeIn(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    version: str = Field(min_length=1, max_length=32)
    purpose: str = Field(min_length=1, max_length=180)
    body: str = Field(min_length=1, max_length=50000)


class ConsentIn(BaseModel):
    subject_ref: str = Field(min_length=1, max_length=120)
    purpose: str = Field(min_length=1, max_length=180)
    event: str = Field(pattern="^(GRANT|WITHDRAW)$")
    notice_id: int | None = None


class PropagationUpdate(BaseModel):
    status: str = Field(pattern="^(SUCCEEDED|FAILED|PENDING)$")
    note: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def require_failure_note(self):
        if self.status == "FAILED" and not self.note.strip():
            raise ValueError("Record a reason when a simulated propagation fails")
        return self


class RightsIn(BaseModel):
    subject_ref: str = Field(min_length=1, max_length=120)
    request_type: str = Field(
        pattern="^(ACCESS|CORRECTION|ERASURE|GRIEVANCE|OTHER_REQUIRES_REVIEW)$"
    )
    details: str = Field(default="", max_length=10000)
    deadline: date | None = None


class RightsUpdate(BaseModel):
    status: str | None = Field(
        default=None, pattern="^(RECEIVED|IN_PROGRESS|ESCALATED|RESOLVED|CLOSED)$"
    )
    verification_status: str | None = Field(default=None, pattern="^(PENDING|VERIFIED|REJECTED)$")
    assigned_to: str | None = Field(default=None, max_length=120)
    deadline: date | None = None
    decision: str | None = Field(default=None, max_length=4000)
    exception_reason: str | None = Field(default=None, max_length=2000)


class RightsActionIn(BaseModel):
    action: str = Field(pattern="^(NOTE|ASSIGN|VERIFY|ESCALATE|EXCEPTION|DECISION)$")
    note: str = Field(min_length=1, max_length=4000)
    value: str = Field(default="", max_length=4000)


class EvidenceCorrection(BaseModel):
    evidence_index: int = Field(ge=0)
    decision: str = Field(pattern="^(ACCEPT|REJECT|EDIT)$")
    corrected_quote: str = Field(default="", max_length=500)
    corrected_label: str = Field(default="", max_length=100)
    note: str = Field(default="", max_length=1000)


class DocumentReviewIn(BaseModel):
    review_status: str = Field(pattern="^(IN_REVIEW|ACCEPTED|REJECTED|NEEDS_CHANGES)$")
    corrections: list[EvidenceCorrection] = Field(default_factory=list, max_length=100)
    review_note: str = Field(default="", max_length=4000)


class AssessmentIn(BaseModel):
    activity_id: int = Field(gt=0)
    notice_id: int | None = Field(default=None, gt=0)
    as_of: date | None = None


class RiskAssessmentIn(BaseModel):
    activity_id: int = Field(gt=0)
    affected_individuals: int | None = Field(default=None, ge=0)
    access_control_maturity: int | None = Field(default=None, ge=0, le=5)
    encrypted_at_rest: bool | None = None
    sharing_arrangement_risk: int | None = Field(default=None, ge=0, le=5)
    incident_history: int | None = Field(default=None, ge=0, le=5)


class RemediationTaskIn(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(default="", max_length=5000)
    assignee: str = Field(default="Unassigned", min_length=1, max_length=254)
    due_date: date | None = None
    priority: str = Field(default="MEDIUM", pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")


class RemediationDetailsIn(BaseModel):
    assignee: str = Field(min_length=1, max_length=254)
    due_date: date | None = None
    priority: str = Field(pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    comment: str = Field(default="", max_length=2000)


class RemediationStatusIn(BaseModel):
    status: str = Field(pattern="^(ASSIGNED|IN_PROGRESS|PENDING_REVIEW|CLOSED)$")
    comment: str = Field(default="", max_length=2000)


class RemediationReviewIn(BaseModel):
    decision: str = Field(pattern="^(APPROVE|REJECT)$")
    comment: str = Field(min_length=1, max_length=2000)


def audit(db, actor, action, object_type, object_id="", details=None):
    db.add(
        AuditEvent(
            actor=actor,
            action=action,
            object_type=object_type,
            object_id=str(object_id),
            details=details or {},
        )
    )


def csv_safe(value):
    """Prevent spreadsheet formula execution when exported values are opened in office software."""
    cell = str(value)
    if cell.lstrip(" \t\r\n")[:1] in {"=", "+", "-", "@"}:
        return "'" + cell
    return cell


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok", "database": "connected", "ruleset": RULESET_VERSION}


@app.post("/api/auth/login")
def login(payload: Login, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    login_user(response, user)
    audit(db, user.email, "login", "user", user.id)
    db.commit()
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "role": user.role,
    }


@app.post("/api/auth/logout")
def logout(response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    response.delete_cookie("privacyops_session", path="/")
    audit(db, user.email, "logout", "user", user.id)
    db.commit()
    return {"status": "logged_out"}


@app.get("/api/auth/me")
def me(user: User = Depends(current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "role": user.role,
    }


@app.get("/api/systems")
def list_systems(db: Session = Depends(get_db), user: User = Depends(current_user)):
    if user.role not in {"administrator", "privacy_officer", "records_officer"}:
        raise HTTPException(403, "Insufficient role")
    return db.scalars(select(System).order_by(System.name)).all()


@app.post("/api/systems", status_code=201)
def create_system(
    data: SystemIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer")),
):
    item = System(**data.model_dump())
    db.add(item)
    db.flush()
    audit(db, user.email, "system.create", "system", item.id)
    db.commit()
    db.refresh(item)
    return item


def data_flow_json(item: DataFlowEdge, systems: dict, activities: dict):
    source = systems.get(item.source_system_id)
    destination = systems.get(item.destination_system_id)
    activity = activities.get(item.activity_id)
    missing = []
    if not item.data_categories:
        missing.append("data_categories")
    if not item.purpose.strip():
        missing.append("purpose")
    if not item.recipient.strip():
        missing.append("recipient")
    if not item.safeguards.strip():
        missing.append("safeguards")
    return jsonable_encoder({
        "id": item.id,
        "source_system_id": item.source_system_id,
        "source_system": source.name if source else "Unavailable system",
        "destination_system_id": item.destination_system_id,
        "destination_system": destination.name if destination else "Unavailable system",
        "activity_id": item.activity_id,
        "activity_name": activity.name if activity else None,
        "data_categories": item.data_categories,
        "purpose": item.purpose,
        "recipient": item.recipient,
        "safeguards": item.safeguards,
        "is_external": item.is_external,
        "missing_fields": missing,
        "is_complete": not missing,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    })


@app.get("/api/data-flows")
def list_data_flows(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer", "reviewer")),
):
    systems = {row.id: row for row in db.scalars(select(System)).all()}
    activities = {row.id: row for row in db.scalars(select(Activity)).all()}
    edges = db.scalars(select(DataFlowEdge).order_by(DataFlowEdge.id)).all()
    return [data_flow_json(edge, systems, activities) for edge in edges]


@app.post("/api/data-flows", status_code=201)
def create_data_flow(
    payload: DataFlowIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer")),
):
    source = db.get(System, payload.source_system_id)
    destination = db.get(System, payload.destination_system_id)
    if not source or not destination:
        raise HTTPException(404, "Source or destination system not found")
    if payload.activity_id is not None and not db.get(Activity, payload.activity_id):
        raise HTTPException(404, "Linked processing activity not found")
    item = DataFlowEdge(**payload.model_dump())
    db.add(item)
    db.flush()
    audit(db, user.email, "data_flow.create", "data_flow", item.id, {"external": item.is_external})
    db.commit()
    db.refresh(item)
    systems = {source.id: source, destination.id: destination}
    activities = {item.activity_id: db.get(Activity, item.activity_id)} if item.activity_id else {}
    return data_flow_json(item, systems, activities)


@app.put("/api/data-flows/{flow_id}")
def update_data_flow(
    flow_id: int,
    payload: DataFlowIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer")),
):
    item = db.get(DataFlowEdge, flow_id)
    if not item:
        raise HTTPException(404, "Data flow not found")
    if not db.get(System, payload.source_system_id) or not db.get(System, payload.destination_system_id):
        raise HTTPException(404, "Source or destination system not found")
    if payload.activity_id is not None and not db.get(Activity, payload.activity_id):
        raise HTTPException(404, "Linked processing activity not found")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.flush()
    audit(db, user.email, "data_flow.update", "data_flow", item.id, {"external": item.is_external})
    db.commit()
    db.refresh(item)
    systems = {row.id: row for row in db.scalars(select(System).where(System.id.in_([item.source_system_id, item.destination_system_id]))).all()}
    activities = {item.activity_id: db.get(Activity, item.activity_id)} if item.activity_id else {}
    return data_flow_json(item, systems, activities)


@app.delete("/api/data-flows/{flow_id}", status_code=204)
def delete_data_flow(
    flow_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer")),
):
    item = db.get(DataFlowEdge, flow_id)
    if not item:
        raise HTTPException(404, "Data flow not found")
    audit(db, user.email, "data_flow.delete", "data_flow", item.id)
    db.delete(item)
    db.commit()
    return Response(status_code=204)


@app.get("/api/activities")
def list_activities(db: Session = Depends(get_db), user: User = Depends(current_user)):
    if user.role == "data_principal":
        raise HTTPException(403, "Insufficient role")
    activities = db.scalars(select(Activity).order_by(Activity.name)).all()
    return [
        jsonable_encoder(
            {
                "id": activity.id,
                "name": activity.name,
                "system_id": activity.system_id,
                "system": (
                    {"id": activity.system.id, "name": activity.system.name}
                    if activity.system
                    else None
                ),
                "purpose": activity.purpose,
                "data_categories": activity.data_categories,
                "data_subject_groups": activity.data_subject_groups,
                "collection_sources": activity.collection_sources,
                "asserted_ground": activity.asserted_ground,
                "applicability_decision": activity.applicability_decision,
                "applicability_note": activity.applicability_note,
                "owner": activity.owner,
                "recipients": activity.recipients,
                "transfer_locations": activity.transfer_locations,
                "retention_days": activity.retention_days,
                "retention_trigger": activity.retention_trigger,
                "deletion_method": activity.deletion_method,
                "includes_children_data": activity.includes_children_data,
                "review_date": activity.review_date,
                "evidence": activity.evidence,
                "created_at": activity.created_at,
            }
        )
        for activity in activities
    ]


@app.get("/api/reports/inventory.csv")
def inventory_report(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("administrator", "privacy_officer", "records_officer", "reviewer")
    ),
):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "activity",
            "system_id",
            "purpose",
            "data_categories",
            "data_subject_groups",
            "collection_sources",
            "asserted_ground",
            "owner",
            "recipients",
            "transfer_locations",
            "retention_days",
            "retention_trigger",
            "deletion_method",
            "includes_children_data",
            "review_date",
            "evidence",
        ]
    )
    for item in db.scalars(select(Activity).order_by(Activity.name)):
        writer.writerow(
            [
                csv_safe(value)
                for value in [
                    item.name,
                    item.system_id or "",
                    item.purpose,
                    "; ".join(item.data_categories or []),
                    "; ".join(item.data_subject_groups or []),
                    "; ".join(item.collection_sources or []),
                    item.asserted_ground,
                    item.owner,
                    "; ".join(item.recipients or []),
                    "; ".join(item.transfer_locations or []),
                    item.retention_days if item.retention_days is not None else "",
                    item.retention_trigger,
                    item.deletion_method,
                    item.includes_children_data,
                    item.review_date or "",
                    "; ".join(item.evidence or []),
                ]
            ]
        )
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=privacyops-inventory.csv"},
    )


@app.post("/api/activities", status_code=201)
def create_activity(
    data: ActivityIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer")),
):
    if data.system_id and not db.get(System, data.system_id):
        raise HTTPException(404, "System not found")
    item = Activity(**data.model_dump())
    db.add(item)
    db.flush()
    audit(db, user.email, "activity.create", "activity", item.id)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/notices")
def list_notices(db: Session = Depends(get_db), user: User = Depends(current_user)):
    if user.role not in {
        "administrator",
        "privacy_officer",
        "records_officer",
        "data_principal",
    }:
        raise HTTPException(403, "Insufficient role")
    return db.scalars(select(Notice).order_by(Notice.published_at.desc())).all()


@app.post("/api/notices", status_code=201)
def create_notice(
    data: NoticeIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer")),
):
    if db.scalar(select(Notice).where(Notice.title == data.title, Notice.version == data.version)):
        raise HTTPException(409, "Notice version already exists")
    item = Notice(**data.model_dump())
    db.add(item)
    db.flush()
    audit(db, user.email, "notice.publish", "notice", item.id)
    db.commit()
    db.refresh(item)
    return item


@app.post("/api/consent-events", status_code=201)
def consent_event(
    data: ConsentIn, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    if user.role not in {"administrator", "privacy_officer", "records_officer"}:
        raise HTTPException(403, "Insufficient role")
    if data.event not in {"GRANT", "WITHDRAW"}:
        raise HTTPException(422, "event must be GRANT or WITHDRAW")
    if data.notice_id and not db.get(Notice, data.notice_id):
        raise HTTPException(404, "Notice not found")
    matching_activities = db.scalars(select(Activity).where(Activity.purpose == data.purpose)).all()
    targets = sorted(
        {target for activity in matching_activities for target in activity.recipients or []}
    )
    propagation_status = (
        "PENDING"
        if data.event == "WITHDRAW" and targets
        else ("NOT_CONFIGURED" if data.event == "WITHDRAW" else "NOT_REQUIRED")
    )
    item = ConsentEvent(**data.model_dump(), propagation_status=propagation_status)
    db.add(item)
    db.flush()
    for target in targets if data.event == "WITHDRAW" else []:
        db.add(ConsentPropagation(consent_event_id=item.id, target=target))
    audit(
        db,
        user.email,
        "consent." + data.event.lower(),
        "consent_event",
        item.id,
        {"purpose": data.purpose},
    )
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/consent-events")
def list_consent_events(db: Session = Depends(get_db), user: User = Depends(current_user)):
    if user.role not in {"administrator", "privacy_officer", "records_officer"}:
        raise HTTPException(403, "Insufficient role")
    events = db.scalars(select(ConsentEvent).order_by(ConsentEvent.occurred_at.desc())).all()
    return [
        jsonable_encoder(
            {
                **{key: getattr(event, key) for key in event.__table__.columns.keys()},
                "propagations": db.scalars(
                    select(ConsentPropagation).where(
                        ConsentPropagation.consent_event_id == event.id
                    )
                ).all(),
            }
        )
        for event in events
    ]


@app.patch("/api/consent-propagations/{propagation_id}")
def update_propagation(
    propagation_id: int,
    payload: PropagationUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer")),
):
    row = db.get(ConsentPropagation, propagation_id)
    if not row:
        raise HTTPException(404, "Propagation target not found")
    if payload.status == "FAILED" and not payload.note.strip():
        raise HTTPException(422, "A failure reason is required")
    row.status = payload.status
    row.note = payload.note.strip()
    row.attempts += 1
    row.updated_at = datetime.now(timezone.utc)
    peers = db.scalars(
        select(ConsentPropagation).where(
            ConsentPropagation.consent_event_id == row.consent_event_id
        )
    ).all()
    if any(peer.status == "PENDING" for peer in peers):
        aggregate = "PENDING"
    elif all(peer.status == "SUCCEEDED" for peer in peers):
        aggregate = "COMPLETED"
    elif all(peer.status == "FAILED" for peer in peers):
        aggregate = "FAILED"
    else:
        aggregate = "PARTIAL"
    event = db.get(ConsentEvent, row.consent_event_id)
    event.propagation_status = aggregate
    audit(
        db,
        user.email,
        "consent.propagation",
        "consent_event",
        event.id,
        {"target": row.target, "status": row.status, "attempt": row.attempts},
    )
    db.commit()
    db.refresh(row)
    return jsonable_encoder({"target": row, "event_status": aggregate})


@app.get("/api/consent-state/{subject_ref}")
def consent_state(
    subject_ref: str, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    if user.role not in {"administrator", "privacy_officer", "records_officer"}:
        raise HTTPException(403, "Insufficient role")
    events = db.scalars(
        select(ConsentEvent)
        .where(ConsentEvent.subject_ref == subject_ref)
        .order_by(ConsentEvent.occurred_at)
    ).all()
    state = {}
    for event in events:
        state[event.purpose] = {
            "effective": event.event == "GRANT",
            "latest_event": event.event,
            "at": event.occurred_at,
            "propagation_status": event.propagation_status,
        }
    return {"subject_ref": subject_ref, "purposes": state, "history": events}


@app.post("/api/rights-requests", status_code=201)
def create_rights(
    data: RightsIn, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    if user.role == "data_principal" and not data.subject_ref.startswith("SYNTH-"):
        raise HTTPException(422, "Data principal requests must use a synthetic identity")
    item = RightsRequest(
        requester_user_id=user.id,
        subject_ref=data.subject_ref,
        request_type=data.request_type,
        details=data.details,
        deadline=data.deadline,
        history=[
            {"at": datetime.now(timezone.utc).isoformat(), "status": "RECEIVED", "by": user.email}
        ],
    )
    db.add(item)
    db.flush()
    db.add(
        RequestAction(
            rights_request_id=item.id,
            actor=user.email,
            action="RECEIVED",
            note="Request received",
            details={"request_type": item.request_type},
        )
    )
    audit(db, user.email, "rights.create", "rights_request", item.id)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/rights-requests")
def list_rights(db: Session = Depends(get_db), user: User = Depends(current_user)):
    query = select(RightsRequest).order_by(RightsRequest.created_at.desc())
    if user.role == "data_principal":
        query = query.where(RightsRequest.requester_user_id == user.id)
    requests = db.scalars(query).all()
    return [
        jsonable_encoder(
            {
                **{key: getattr(item, key) for key in item.__table__.columns.keys()},
                "actions": db.scalars(
                    select(RequestAction)
                    .where(RequestAction.rights_request_id == item.id)
                    .order_by(RequestAction.occurred_at)
                ).all(),
            }
        )
        for item in requests
    ]


@app.patch("/api/rights-requests/{request_id}")
def update_rights(
    request_id: int,
    payload: RightsUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("administrator", "privacy_officer", "records_officer", "reviewer")
    ),
):
    item = db.get(RightsRequest, request_id)
    if not item:
        raise HTTPException(404, "Request not found")
    normalized = payload.model_dump(exclude_unset=True)
    if normalized.get("status") == "RESOLVED" and item.verification_status != "VERIFIED":
        raise HTTPException(409, "Verify the requester before resolving this request")
    if "exception_reason" in normalized and not normalized["exception_reason"].strip():
        raise HTTPException(422, "An exception reason is required")
    normalized_json = jsonable_encoder(normalized)
    for key, value in normalized.items():
        setattr(item, key, value)
    item.history = [
        *item.history,
        {
            "at": datetime.now(timezone.utc).isoformat(),
            "changes": normalized_json,
            "by": user.email,
        },
    ]
    audit(db, user.email, "rights.update", "rights_request", item.id, normalized_json)
    db.add(
        RequestAction(
            rights_request_id=item.id,
            actor=user.email,
            action="UPDATE",
            note="Request fields updated",
            details=normalized_json,
        )
    )
    db.commit()
    db.refresh(item)
    return item


@app.post("/api/rights-requests/{request_id}/actions", status_code=201)
def add_rights_action(
    request_id: int,
    payload: RightsActionIn,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("administrator", "privacy_officer", "records_officer", "reviewer")
    ),
):
    item = db.get(RightsRequest, request_id)
    if not item:
        raise HTTPException(404, "Request not found")
    value = payload.value.strip()
    details = {}
    if payload.action == "ASSIGN":
        if not value:
            raise HTTPException(422, "Choose an assignee")
        item.assigned_to = value
        details["assigned_to"] = value
    elif payload.action == "VERIFY":
        if value not in {"VERIFIED", "REJECTED", "PENDING"}:
            raise HTTPException(422, "Verification must be VERIFIED, REJECTED, or PENDING")
        item.verification_status = value
        details["verification_status"] = value
    elif payload.action == "ESCALATE":
        item.status = "ESCALATED"
        details["status"] = "ESCALATED"
    elif payload.action == "EXCEPTION":
        item.exception_reason = value or payload.note.strip()
        details["exception_reason"] = item.exception_reason
    elif payload.action == "DECISION":
        if item.verification_status != "VERIFIED":
            raise HTTPException(409, "Verify the requester before recording a decision")
        item.decision = value or payload.note.strip()
        item.status = "RESOLVED"
        details.update({"decision": item.decision, "status": "RESOLVED"})
    now = datetime.now(timezone.utc)
    entry = {
        "at": now.isoformat(),
        "action": payload.action,
        "note": payload.note.strip(),
        "details": details,
        "by": user.email,
    }
    item.history = [*item.history, entry]
    action = RequestAction(
        rights_request_id=item.id,
        actor=user.email,
        action=payload.action,
        note=payload.note.strip(),
        details=details,
    )
    db.add(action)
    audit(db, user.email, "rights." + payload.action.lower(), "rights_request", item.id, details)
    db.commit()
    db.refresh(item)
    return item


@app.post("/api/assessments", status_code=201)
def assess(
    payload: AssessmentIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "reviewer")),
):
    activity = db.get(Activity, payload.activity_id)
    if not activity:
        raise HTTPException(404, "Activity not found")
    if payload.notice_id is not None and not db.get(Notice, payload.notice_id):
        raise HTTPException(404, "Notice not found")
    results = evaluate(
        {
            "retention_days": activity.retention_days,
            "evidence": activity.evidence,
            "purpose": activity.purpose,
            "asserted_ground": activity.asserted_ground,
            "applicability_decision": activity.applicability_decision,
            "applicability_note": activity.applicability_note,
        },
        payload.as_of or date.today(),
        payload.notice_id,
    )
    record = Assessment(
        ruleset_version=RULESET_VERSION,
        evaluated_by=user.email,
        activity_id=activity.id,
        results=results,
    )
    db.add(record)
    db.flush()
    audit(
        db,
        user.email,
        "assessment.run",
        "assessment",
        record.id,
        {
            "activity_id": activity.id,
            "ruleset": RULESET_VERSION,
            "as_of": (payload.as_of or date.today()).isoformat(),
        },
    )
    db.commit()
    db.refresh(record)
    return record


@app.get("/api/assessments")
def assessments(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "reviewer")),
):
    return db.scalars(select(Assessment).order_by(Assessment.evaluated_at.desc())).all()


@app.get("/api/assessments/{assessment_id}/report")
def assessment_report(
    assessment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    record = db.get(Assessment, assessment_id)
    if not record:
        raise HTTPException(404, "Assessment not found")
    if user.role not in {"administrator", "privacy_officer", "reviewer"}:
        raise HTTPException(403, "Insufficient role")
    return JSONResponse(
        jsonable_encoder(
            {
                "assessment_id": record.id,
                "activity_id": record.activity_id,
                "ruleset_version": record.ruleset_version,
                "evaluated_at": record.evaluated_at,
                "evaluated_by": record.evaluated_by,
                "results": record.results,
                "disclaimer": "Readiness support only; human legal review required.",
            }
        )
    )


@app.get("/api/risks/methodology")
def risk_methodology(user: User = Depends(current_user)):
    return {
        "version": METHODOLOGY_VERSION,
        "scale": "0-100 weighted project-defined prioritization heuristic",
        "categories": {"LOW": "0-24", "MODERATE": "25-49", "HIGH": "50-74", "CRITICAL": "75-100"},
        "weights_percent": {
            "data_sensitivity": 25, "affected_individuals": 20, "external_recipients": 15,
            "retention_duration": 10, "access_control": 10, "security_safeguards": 10,
            "sharing_arrangements": 5, "incident_history": 5,
        },
        "warning": "A project-defined prioritization aid; not scientifically validated, legal advice, or a compliance finding.",
    }


@app.post("/api/risks/assessments", status_code=201)
def create_risk_assessment(
    payload: RiskAssessmentIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "reviewer")),
):
    activity = db.get(Activity, payload.activity_id)
    if not activity:
        raise HTTPException(404, "Activity not found")
    inputs = validate_inputs(payload.model_dump(exclude={"activity_id"}, exclude_none=True))
    result = score_activity(activity, inputs)
    assessment = RiskAssessment(
        activity_id=activity.id,
        methodology_version=result["methodology_version"],
        score=result["score"], category=result["category"], confidence=result["confidence"],
        inputs=result["inputs"], factors=result["factors"], limitations=result["limitations"],
        evaluated_by=user.email,
    )
    db.add(assessment)
    db.flush()
    audit(db, user.email, "risk.assess", "activity", activity.id, {
        "risk_assessment_id": assessment.id, "score": assessment.score,
        "category": assessment.category, "methodology_version": assessment.methodology_version,
    })
    db.commit()
    db.refresh(assessment)
    return jsonable_encoder({
        "id": assessment.id, "activity_id": assessment.activity_id,
        "methodology_version": assessment.methodology_version, "score": assessment.score,
        "category": assessment.category, "confidence": assessment.confidence,
        "inputs": assessment.inputs, "factors": assessment.factors,
        "limitations": assessment.limitations, "evaluated_by": assessment.evaluated_by,
        "evaluated_at": assessment.evaluated_at,
    })


@app.get("/api/risks/assessments")
def list_risk_assessments(
    activity_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "reviewer")),
):
    query = select(RiskAssessment).order_by(RiskAssessment.evaluated_at.desc())
    if activity_id is not None:
        query = query.where(RiskAssessment.activity_id == activity_id)
    items = db.scalars(query.limit(500)).all()
    return jsonable_encoder(items)


def remediation_json(item: RemediationTask, evidence_count: int, evidence_files=None):
    return jsonable_encoder({
        "id": item.id, "assessment_id": item.assessment_id, "rule_id": item.rule_id,
        "title": item.title, "description": item.description, "assignee": item.assignee,
        "due_date": item.due_date, "priority": item.priority, "status": item.status,
        "created_by": item.created_by, "reviewer_comment": item.reviewer_comment,
        "evidence_count": evidence_count, "evidence": evidence_files or [], "history": item.history,
        "created_at": item.created_at, "updated_at": item.updated_at,
    })


def remediation_history(item, user, action, old_status=None, comment=""):
    entry = {"actor": user.email, "action": action, "at": datetime.now(timezone.utc).isoformat()}
    if old_status:
        entry["from_status"] = old_status
    entry["to_status"] = item.status
    if comment:
        entry["comment"] = comment
    item.history = [*(item.history or []), entry]


@app.get("/api/remediation/tasks")
def list_remediation_tasks(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer", "reviewer")),
):
    tasks = db.scalars(select(RemediationTask).order_by(RemediationTask.created_at.desc())).all()
    counts = dict(db.execute(select(RemediationEvidence.task_id, func.count(RemediationEvidence.id)).group_by(RemediationEvidence.task_id)).all())
    evidence_rows = db.scalars(select(RemediationEvidence).order_by(RemediationEvidence.created_at)).all()
    evidence_by_task: dict[int, list] = {}
    for evidence in evidence_rows:
        evidence_by_task.setdefault(evidence.task_id, []).append({
            "id": evidence.id, "filename": evidence.filename, "sha256": evidence.sha256,
            "size_bytes": evidence.size_bytes, "uploaded_by": evidence.uploaded_by,
            "created_at": evidence.created_at,
        })
    return [remediation_json(item, counts.get(item.id, 0), evidence_by_task.get(item.id, [])) for item in tasks]


@app.post("/api/remediation/tasks", status_code=201)
def create_remediation_task(
    payload: RemediationTaskIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer")),
):
    item = RemediationTask(
        **payload.model_dump(),
        status="ASSIGNED" if payload.assignee.strip().casefold() != "unassigned" else "OPEN",
        created_by=user.email,
        history=[],
    )
    db.add(item)
    db.flush()
    remediation_history(item, user, "CREATED")
    audit(db, user.email, "remediation.create", "remediation_task", item.id)
    db.commit()
    db.refresh(item)
    return remediation_json(item, 0)


@app.post("/api/remediation/tasks/from-assessment/{assessment_id}", status_code=201)
def create_tasks_from_assessment(
    assessment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer")),
):
    assessment = db.get(Assessment, assessment_id)
    if not assessment:
        raise HTTPException(404, "Assessment not found")
    created = []
    for finding in assessment.results or []:
        if finding.get("status") != "POTENTIAL_GAP":
            continue
        rule_id = str(finding.get("rule_id", ""))
        if not rule_id:
            continue
        existing = db.scalar(select(RemediationTask).where(
            RemediationTask.assessment_id == assessment.id,
            RemediationTask.rule_id == rule_id,
        ))
        if existing:
            continue
        item = RemediationTask(
            assessment_id=assessment.id,
            rule_id=rule_id,
            title=f"Review and address {rule_id}",
            description=finding.get(
                "explanation",
                finding.get("reasoning", "Review the assessment finding and determine appropriate remediation."),
            ),
            assignee="Unassigned", priority="HIGH", created_by=user.email, history=[],
        )
        db.add(item)
        db.flush()
        remediation_history(item, user, "GENERATED_FROM_ASSESSMENT")
        audit(db, user.email, "remediation.generate", "remediation_task", item.id, {"assessment_id": assessment.id, "rule_id": rule_id})
        created.append(item)
    db.commit()
    return [remediation_json(item, 0) for item in created]


@app.patch("/api/remediation/tasks/{task_id}")
def update_remediation_status(
    task_id: int,
    payload: RemediationStatusIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer")),
):
    item = db.get(RemediationTask, task_id)
    if not item:
        raise HTTPException(404, "Remediation task not found")
    old_status = item.status
    allowed = {
        "OPEN": {"ASSIGNED", "IN_PROGRESS"},
        "ASSIGNED": {"IN_PROGRESS"},
        "IN_PROGRESS": {"PENDING_REVIEW"},
        "REJECTED": {"IN_PROGRESS"},
        "APPROVED": {"CLOSED"},
    }
    if payload.status not in allowed.get(old_status, set()):
        raise HTTPException(409, f"Cannot move a task from {old_status} to {payload.status}")
    if payload.status == "PENDING_REVIEW":
        if item.assignee in {"", "Unassigned"}:
            raise HTTPException(409, "Assign an owner before requesting review")
        if not db.scalar(select(func.count(RemediationEvidence.id)).where(RemediationEvidence.task_id == item.id)):
            raise HTTPException(409, "Upload evidence before requesting review")
    item.status = payload.status
    remediation_history(item, user, "STATUS_CHANGED", old_status, payload.comment)
    audit(db, user.email, "remediation.status", "remediation_task", item.id, {"from": old_status, "to": item.status})
    db.commit()
    db.refresh(item)
    count = db.scalar(select(func.count(RemediationEvidence.id)).where(RemediationEvidence.task_id == item.id)) or 0
    return remediation_json(item, count)


@app.patch("/api/remediation/tasks/{task_id}/details")
def update_remediation_details(
    task_id: int,
    payload: RemediationDetailsIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer")),
):
    item = db.get(RemediationTask, task_id)
    if not item:
        raise HTTPException(404, "Remediation task not found")
    if item.status in {"PENDING_REVIEW", "APPROVED", "CLOSED"}:
        raise HTTPException(409, "Assignment details are locked during or after review")
    old_status = item.status
    previous = {"assignee": item.assignee, "due_date": item.due_date.isoformat() if item.due_date else None, "priority": item.priority}
    item.assignee = payload.assignee.strip() or "Unassigned"
    item.due_date = payload.due_date
    item.priority = payload.priority
    if item.status == "OPEN" and item.assignee != "Unassigned":
        item.status = "ASSIGNED"
    remediation_history(item, user, "DETAILS_UPDATED", old_status if item.status != old_status else None, payload.comment)
    audit(db, user.email, "remediation.details", "remediation_task", item.id, {"previous": previous, "assignee": item.assignee, "priority": item.priority})
    db.commit()
    db.refresh(item)
    count = db.scalar(select(func.count(RemediationEvidence.id)).where(RemediationEvidence.task_id == item.id)) or 0
    return remediation_json(item, count)


@app.post("/api/remediation/tasks/{task_id}/review")
def review_remediation_task(
    task_id: int,
    payload: RemediationReviewIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "reviewer")),
):
    item = db.get(RemediationTask, task_id)
    if not item:
        raise HTTPException(404, "Remediation task not found")
    if item.status != "PENDING_REVIEW":
        raise HTTPException(409, "Only tasks pending review can be approved or rejected")
    if item.assignee.casefold() == user.email.casefold() or item.created_by.casefold() == user.email.casefold():
        raise HTTPException(403, "Task assignees cannot approve their own remediation evidence")
    old_status = item.status
    item.status = "APPROVED" if payload.decision == "APPROVE" else "REJECTED"
    item.reviewer_comment = payload.comment
    remediation_history(item, user, payload.decision, old_status, payload.comment)
    audit(db, user.email, "remediation.review", "remediation_task", item.id, {"decision": payload.decision})
    db.commit()
    db.refresh(item)
    count = db.scalar(select(func.count(RemediationEvidence.id)).where(RemediationEvidence.task_id == item.id)) or 0
    return remediation_json(item, count)


@app.post("/api/remediation/tasks/{task_id}/evidence", status_code=201)
async def upload_remediation_evidence(
    task_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer")),
):
    item = db.get(RemediationTask, task_id)
    if not item:
        raise HTTPException(404, "Remediation task not found")
    content = await file.read(MAX_FILE_BYTES + 1)
    try:
        filename, media_type, extracted_text = extract_text(file.filename, content)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    evidence = RemediationEvidence(
        task_id=item.id, filename=filename, media_type=media_type,
        sha256=hashlib.sha256(content).hexdigest(), size_bytes=len(content),
        extracted_text=extracted_text, uploaded_by=user.email,
    )
    db.add(evidence)
    db.flush()
    remediation_history(item, user, "EVIDENCE_UPLOADED", comment=filename)
    audit(db, user.email, "remediation.evidence", "remediation_task", item.id, {"evidence_id": evidence.id, "sha256": evidence.sha256})
    db.commit()
    return {"id": evidence.id, "task_id": item.id, "filename": filename, "sha256": evidence.sha256, "size_bytes": evidence.size_bytes, "created_at": evidence.created_at}


@app.get("/api/remediation/evidence/{evidence_id}")
def get_remediation_evidence(
    evidence_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "records_officer", "reviewer")),
):
    evidence = db.get(RemediationEvidence, evidence_id)
    if not evidence:
        raise HTTPException(404, "Remediation evidence not found")
    return {"id": evidence.id, "task_id": evidence.task_id, "filename": evidence.filename, "sha256": evidence.sha256, "uploaded_by": evidence.uploaded_by, "created_at": evidence.created_at, "extracted_text": evidence.extracted_text}


@app.get("/api/audit-events")
def audit_events(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "reviewer")),
):
    return db.scalars(select(AuditEvent).order_by(AuditEvent.occurred_at.desc()).limit(200)).all()


@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)):
    activities = db.scalars(select(Activity)).all()
    rights_requests = db.scalars(select(RightsRequest)).all()
    consent_events = db.scalars(
        select(ConsentEvent).order_by(ConsentEvent.occurred_at, ConsentEvent.id)
    ).all()
    assessments = db.scalars(select(Assessment)).all()
    documents = db.scalars(select(ReviewedDocument)).all()
    audit_rows = db.scalars(
        select(AuditEvent).order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc()).limit(5)
    ).all()

    latest_consent: dict[tuple[str, str], ConsentEvent] = {}
    for event in consent_events:
        latest_consent[(event.subject_ref, event.purpose)] = event
    consent_summary = {"ACTIVE": 0, "WITHDRAWN": 0}
    for event in latest_consent.values():
        if event.event == "GRANT":
            consent_summary["ACTIVE"] += 1
        elif event.event == "WITHDRAW":
            consent_summary["WITHDRAWN"] += 1

    outcome_counts = {"PASS": 0, "POTENTIAL_GAP": 0, "NOT_APPLICABLE": 0, "INSUFFICIENT_EVIDENCE": 0}
    human_review_count = 0
    for assessment in assessments:
        for finding in assessment.results or []:
            outcome = finding.get("status")
            if outcome in outcome_counts:
                outcome_counts[outcome] += 1
            if finding.get("human_review_required"):
                human_review_count += 1

    return {
        "systems": len(db.scalars(select(System)).all()),
        "activities": len(activities),
        "activities_with_retention": sum(a.retention_days is not None for a in activities),
        "open_requests": len(
            [r for r in rights_requests if r.status not in {"RESOLVED", "CLOSED"}]
        ),
        "consent": consent_summary,
        "pending_reviews": sum(
            doc.review_status in {"PENDING", "IN_REVIEW", "NEEDS_CHANGES"} for doc in documents
        ),
        "findings_by_outcome": outcome_counts,
        "findings_requiring_review": human_review_count,
        "recent_audit_events": [
            {
                "actor": row.actor,
                "action": row.action,
                "object_type": row.object_type,
                "object_id": row.object_id,
                "occurred_at": row.occurred_at,
            }
            for row in audit_rows
        ] if user.role != "data_principal" else [],
        "assessments": len(assessments),
        "assessment_date": date.today().isoformat(),
        "ruleset": RULESET_VERSION,
    }


@app.get("/api/rules")
def rules():
    from .rules import RULES

    return {
        "ruleset_version": RULESET_VERSION,
        "rules": RULES,
        "disclaimer": "Readiness aid only. Human legal review required.",
    }


@app.post("/api/documents/analyze")
def document_analyze(
    payload: dict,
    user: User = Depends(
        require_roles("administrator", "privacy_officer", "records_officer", "reviewer")
    ),
):
    text = payload.get("text", "")
    if not isinstance(text, str) or not text.strip():
        raise HTTPException(422, "text is required")
    try:
        return analyze_document(text)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


def document_json(item: ReviewedDocument, include_text: bool = False):
    payload = {
        "id": item.id,
        "filename": item.filename,
        "media_type": item.media_type,
        "sha256": item.sha256,
        "size_bytes": item.size_bytes,
        "extraction": item.extraction,
        "review_status": item.review_status,
        "corrections": item.corrections,
        "reviewed_by": item.reviewed_by,
        "review_note": item.review_note,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }
    if include_text:
        payload["extracted_text"] = item.extracted_text
    return jsonable_encoder(payload)


@app.post("/api/documents/upload", status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("administrator", "privacy_officer", "records_officer", "reviewer")
    ),
):
    content = await file.read(5 * 1024 * 1024 + 1)
    try:
        filename, media_type, extracted = extract_text(file.filename, content)
        extraction = analyze_document(extracted)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    item = ReviewedDocument(
        filename=filename,
        media_type=media_type,
        sha256=hashlib.sha256(content).hexdigest(),
        size_bytes=len(content),
        extracted_text=extracted,
        extraction=extraction,
        review_status="PENDING",
    )
    db.add(item)
    db.flush()
    audit(
        db,
        user.email,
        "document.upload",
        "document",
        item.id,
        {"filename": filename, "sha256": item.sha256, "size_bytes": item.size_bytes},
    )
    db.commit()
    db.refresh(item)
    return document_json(item)


@app.get("/api/documents")
def list_documents(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("administrator", "privacy_officer", "records_officer", "reviewer")
    ),
):
    items = db.scalars(select(ReviewedDocument).order_by(ReviewedDocument.created_at.desc())).all()
    return [document_json(item) for item in items]


@app.get("/api/documents/{document_id}")
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("administrator", "privacy_officer", "records_officer", "reviewer")
    ),
):
    item = db.get(ReviewedDocument, document_id)
    if not item:
        raise HTTPException(404, "Document not found")
    return document_json(item, include_text=True)


@app.patch("/api/documents/{document_id}/review")
def review_document(
    document_id: int,
    payload: DocumentReviewIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer", "reviewer")),
):
    item = db.get(ReviewedDocument, document_id)
    if not item:
        raise HTTPException(404, "Document not found")
    candidate_evidence = item.extraction.get("evidence", [])
    corrections = [entry.model_dump() for entry in payload.corrections]
    seen = set()
    for correction in corrections:
        index = correction["evidence_index"]
        if index >= len(candidate_evidence) or index in seen:
            raise HTTPException(
                422, "Evidence corrections must reference distinct existing evidence items"
            )
        seen.add(index)
        if correction["decision"] == "EDIT":
            quote = correction["corrected_quote"]
            if not quote or quote not in item.extracted_text:
                raise HTTPException(
                    422, "Edited evidence must be an exact quote from extracted text"
                )
            if not correction["corrected_label"].strip():
                raise HTTPException(422, "Edited evidence requires a label")
            if correction["corrected_label"] not in EVIDENCE_LABELS:
                raise HTTPException(422, "Edited evidence label is not supported")
    item.review_status = payload.review_status
    item.corrections = corrections
    item.review_note = payload.review_note.strip()
    item.reviewed_by = user.email
    item.updated_at = datetime.now(timezone.utc)
    audit(
        db,
        user.email,
        "document.review",
        "document",
        item.id,
        {"status": item.review_status, "correction_count": len(corrections)},
    )
    db.commit()
    db.refresh(item)
    return document_json(item)


@app.delete("/api/documents/{document_id}", status_code=204)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "privacy_officer")),
):
    item = db.get(ReviewedDocument, document_id)
    if not item:
        raise HTTPException(404, "Document not found")
    audit(
        db,
        user.email,
        "document.delete",
        "document",
        item.id,
        {"filename": item.filename, "sha256": item.sha256},
    )
    db.delete(item)
    db.commit()
    return Response(status_code=204)


@app.post("/api/dev/bootstrap")
def bootstrap(request: Request, db: Session = Depends(get_db)):
    if os.getenv("APP_ENV", "local") != "local":
        raise HTTPException(404, "Not found")
    if not request.client or request.client.host not in {"127.0.0.1", "::1", "testclient"}:
        raise HTTPException(404, "Not found")
    if db.scalar(select(User.id).limit(1)):
        raise HTTPException(409, "Bootstrap is only available before the first user exists")
    email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "admin@example.test").lower()
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
    if len(password) < 14 or password == "ChangeThisLocalOnly123!":
        raise HTTPException(
            503, "Set BOOTSTRAP_ADMIN_PASSWORD to a unique password of at least 14 characters"
        )
    user = User(
        email=email,
        display_name="Local Administrator",
        password_hash=hash_password(password),
        role="administrator",
    )
    db.add(user)
    db.flush()
    audit(db, email, "bootstrap", "user", user.id)
    db.commit()
    return {"status": "created", "email": email, "role": "administrator"}
