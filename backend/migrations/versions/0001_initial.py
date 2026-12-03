"""Initial PrivacyOps Edu schema (before explicit applicability review fields)."""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(256), nullable=False),
        sa.Column("role", sa.String(32), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table(
        "systems",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("owner", sa.String(160), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_systems_name", "systems", ["name"])
    op.create_table(
        "activities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("system_id", sa.Integer(), sa.ForeignKey("systems.id", ondelete="SET NULL")),
        sa.Column("purpose", sa.Text(), nullable=False),
        sa.Column("data_categories", sa.JSON(), nullable=False),
        sa.Column("asserted_ground", sa.String(80), nullable=False),
        sa.Column("owner", sa.String(160), nullable=False),
        sa.Column("recipients", sa.JSON(), nullable=False),
        sa.Column("retention_days", sa.Integer()),
        sa.Column("review_date", sa.Date()),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_activities_name", "activities", ["name"])
    op.create_table(
        "notices",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("version", sa.String(32), nullable=False),
        sa.Column("purpose", sa.String(180), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "consent_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("subject_ref", sa.String(120), nullable=False),
        sa.Column("purpose", sa.String(180), nullable=False),
        sa.Column("event", sa.String(20), nullable=False),
        sa.Column("notice_id", sa.Integer(), sa.ForeignKey("notices.id")),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("propagation_status", sa.String(32), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
    )
    op.create_index("ix_consent_events_subject_ref", "consent_events", ["subject_ref"])
    op.create_index("ix_consent_events_purpose", "consent_events", ["purpose"])
    op.create_table(
        "rights_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "requester_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")
        ),
        sa.Column("subject_ref", sa.String(120), nullable=False),
        sa.Column("request_type", sa.String(40), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("verification_status", sa.String(32), nullable=False),
        sa.Column("assigned_to", sa.String(120), nullable=False),
        sa.Column("deadline", sa.Date()),
        sa.Column("history", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_rights_requests_requester_user_id", "rights_requests", ["requester_user_id"]
    )
    op.create_index("ix_rights_requests_subject_ref", "rights_requests", ["subject_ref"])
    op.create_table(
        "assessments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ruleset_version", sa.String(40), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("evaluated_by", sa.String(254), nullable=False),
        sa.Column(
            "activity_id",
            sa.Integer(),
            sa.ForeignKey("activities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("results", sa.JSON(), nullable=False),
    )
    op.create_index("ix_assessments_activity_id", "assessments", ["activity_id"])
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("actor", sa.String(254), nullable=False),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("object_type", sa.String(80), nullable=False),
        sa.Column("object_id", sa.String(80), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_audit_events_action", "audit_events", ["action"])


def downgrade():
    op.drop_table("audit_events")
    op.drop_index("ix_assessments_activity_id", table_name="assessments")
    op.drop_table("assessments")
    op.drop_index("ix_rights_requests_subject_ref", table_name="rights_requests")
    op.drop_index("ix_rights_requests_requester_user_id", table_name="rights_requests")
    op.drop_table("rights_requests")
    op.drop_index("ix_consent_events_purpose", table_name="consent_events")
    op.drop_index("ix_consent_events_subject_ref", table_name="consent_events")
    op.drop_table("consent_events")
    op.drop_table("notices")
    op.drop_index("ix_activities_name", table_name="activities")
    op.drop_table("activities")
    op.drop_index("ix_systems_name", table_name="systems")
    op.drop_table("systems")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
