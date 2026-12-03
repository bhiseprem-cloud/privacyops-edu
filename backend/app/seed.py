from sqlalchemy import select
from .db import Base, SessionLocal, engine
from .models import Activity, DataFlowEdge, Notice, RightsRequest, System, User
from .security import hash_password


def seed():
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        roles = [
            "administrator",
            "privacy_officer",
            "records_officer",
            "reviewer",
            "data_principal",
        ]
        for role in roles:
            email = {
                "administrator": "admin@example.test",
                "privacy_officer": "privacy@example.test",
                "records_officer": "records@example.test",
                "reviewer": "reviewer@example.test",
                "data_principal": "principal@example.test",
            }[role]
            if not db.scalar(select(User).where(User.email == email)):
                db.add(
                    User(
                        email=email,
                        display_name=role.replace("_", " ").title(),
                        password_hash=hash_password("LocalDemoOnly123!"),
                        role=role,
                    )
                )
        definitions = [
            ("Campus SIS", "Synthetic student information system", "Registrar's office"),
            ("Learning Hub", "Course delivery and learning management", "Academic technology"),
            ("Campus Finance", "Fee and scholarship administration", "Finance office"),
            ("Admissions Portal", "Synthetic application intake", "Admissions office"),
            ("Attendance Register", "Synthetic class attendance records", "Academic office"),
            ("Examination System", "Synthetic examination scheduling and records", "Examinations office"),
            ("Digital Library", "Synthetic library account and circulation service", "Library office"),
            ("Payment Gateway", "External synthetic payment processor", "Finance office"),
            ("Cloud Storage", "External synthetic course-file storage", "Academic technology"),
        ]
        systems = {}
        for name, description, owner in definitions:
            obj = db.scalar(select(System).where(System.name == name))
            if not obj:
                obj = System(name=name, description=description, owner=owner)
                db.add(obj)
                db.flush()
            systems[name] = obj
        activities = [
            (
                "Student attendance",
                "Record class attendance for academic administration",
                ["student identifier", "attendance record"],
                "CERTAIN_LEGITIMATE_USE",
                "Campus SIS",
                365,
            ),
            (
                "Course registration",
                "Enable students to select and administer courses",
                ["student identifier", "course selections"],
                "CONSENT",
                "Campus SIS",
                730,
            ),
            (
                "Examination administration",
                "Schedule and administer examinations",
                ["student identifier", "assessment records"],
                "UNASSESSED",
                "Campus SIS",
                None,
            ),
            (
                "Parent or guardian communication",
                "Send educational updates to a synthetic guardian contact",
                ["guardian contact"],
                "UNASSESSED",
                "Campus SIS",
                None,
            ),
            (
                "Learning management",
                "Provide course materials and assignment submission",
                ["student identifier", "course activity"],
                "UNASSESSED",
                "Learning Hub",
                None,
            ),
            (
                "Fee management",
                "Administer tuition fee invoices and payment status",
                ["student identifier", "fee status"],
                "UNASSESSED",
                "Campus Finance",
                None,
            ),
            (
                "Faculty administration",
                "Maintain synthetic faculty assignment records",
                ["staff identifier", "department"],
                "UNASSESSED",
                "Campus SIS",
                None,
            ),
        ]
        for name, purpose, categories, ground, system_name, retention in activities:
            if not db.scalar(select(Activity).where(Activity.name == name)):
                db.add(
                    Activity(
                        name=name,
                        purpose=purpose,
                        data_categories=categories,
                        asserted_ground=ground,
                        owner=systems[system_name].owner,
                        system_id=systems[system_name].id,
                        retention_days=retention,
                        evidence=["seed://policy/retention-review-v1"] if retention else [],
                    )
                )
        if not db.scalar(
            select(Notice).where(
                Notice.title == "Student services privacy notice", Notice.version == "1.0"
            )
        ):
            db.add(
                Notice(
                    title="Student services privacy notice",
                    version="1.0",
                    purpose="Course registration",
                    body="Synthetic notice for demonstration. Replace with institution-approved content.",
                )
            )

        db.flush()
        activity_by_name = {item.name: item for item in db.scalars(select(Activity)).all()}
        flow_definitions = [
            ("Admissions Portal", "Campus SIS", "Course registration", ["student identifier", "course selections"], "Create the student services record", "Campus registrar", "Role-based access; annual access review", False),
            ("Campus SIS", "Learning Hub", "Learning management", ["student identifier", "course activity"], "Provide enrolled students course access", "Academic technology", "Institution-managed accounts; access logging", False),
            ("Campus SIS", "Attendance Register", "Student attendance", ["student identifier", "attendance record"], "Record class attendance", "Academic office", "Staff role restrictions; retention review", False),
            ("Campus SIS", "Examination System", "Examination administration", ["student identifier", "assessment records"], "Schedule examinations and record results", "Examinations office", "Restricted examiner access", False),
            ("Campus SIS", "Digital Library", "Course registration", ["student identifier"], "Enable synthetic library account linking", "Library office", "Limited identifier; staff access controls", False),
            ("Campus Finance", "Payment Gateway", "Fee management", ["student identifier", "fee status"], "Simulate fee payment processing", "Synthetic Payment Gateway", "Tokenized demo reference; no real payment data", True),
            ("Learning Hub", "Cloud Storage", "Learning management", ["student identifier", "course activity"], "Store synthetic course files", "Synthetic Cloud Storage", "Encryption and access policy asserted for demo", True),
        ]
        for source_name, destination_name, activity_name, categories, purpose, recipient, safeguards, external in flow_definitions:
            source, destination = systems[source_name], systems[destination_name]
            activity = activity_by_name.get(activity_name)
            exists = db.scalar(select(DataFlowEdge).where(
                DataFlowEdge.source_system_id == source.id,
                DataFlowEdge.destination_system_id == destination.id,
                DataFlowEdge.activity_id == (activity.id if activity else None),
            ))
            if not exists:
                db.add(DataFlowEdge(
                    source_system_id=source.id,
                    destination_system_id=destination.id,
                    activity_id=activity.id if activity else None,
                    data_categories=categories,
                    purpose=purpose,
                    recipient=recipient,
                    safeguards=safeguards,
                    is_external=external,
                ))
        if not db.scalar(
            select(RightsRequest).where(RightsRequest.subject_ref == "SYNTH-PRINCIPAL-001")
        ):
            principal = db.scalar(select(User).where(User.email == "principal@example.test"))
            db.add(
                RightsRequest(
                    requester_user_id=principal.id if principal else None,
                    subject_ref="SYNTH-PRINCIPAL-001",
                    request_type="ACCESS",
                    details="Synthetic demonstration request",
                    history=[],
                )
            )


if __name__ == "__main__":
    seed()
    print("Synthetic demo data seeded. Local demo password for seeded users: LocalDemoOnly123!")
