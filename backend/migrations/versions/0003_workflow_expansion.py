"""Expand inventory, consent propagation, rights actions and document review."""

from alembic import op
import sqlalchemy as sa

revision = "0003_workflow_expansion"
down_revision = "0002_activity_applicability"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "activities",
        sa.Column("data_subject_groups", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "activities",
        sa.Column("collection_sources", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "activities",
        sa.Column("transfer_locations", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "activities", sa.Column("retention_trigger", sa.Text(), nullable=False, server_default="")
    )
    op.add_column(
        "activities", sa.Column("deletion_method", sa.Text(), nullable=False, server_default="")
    )
    op.add_column(
        "activities",
        sa.Column(
            "includes_children_data", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
    )
    op.add_column(
        "rights_requests", sa.Column("decision", sa.Text(), nullable=False, server_default="")
    )
    op.add_column(
        "rights_requests",
        sa.Column("exception_reason", sa.Text(), nullable=False, server_default=""),
    )
    op.create_table(
        "consent_propagations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "consent_event_id",
            sa.Integer(),
            sa.ForeignKey("consent_events.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("target", sa.String(180), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="PENDING"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("note", sa.Text(), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_consent_propagations_consent_event_id", "consent_propagations", ["consent_event_id"]
    )
    op.create_table(
        "request_actions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "rights_request_id",
            sa.Integer(),
            sa.ForeignKey("rights_requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("actor", sa.String(254), nullable=False),
        sa.Column("action", sa.String(40), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_request_actions_rights_request_id", "request_actions", ["rights_request_id"]
    )
    op.create_table(
        "reviewed_documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("filename", sa.String(180), nullable=False),
        sa.Column("media_type", sa.String(100), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False),
        sa.Column("extraction", sa.JSON(), nullable=False),
        sa.Column("review_status", sa.String(24), nullable=False, server_default="PENDING"),
        sa.Column("corrections", sa.JSON(), nullable=False),
        sa.Column("reviewed_by", sa.String(254), nullable=False, server_default=""),
        sa.Column("review_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_reviewed_documents_sha256", "reviewed_documents", ["sha256"])


def downgrade():
    op.drop_index("ix_reviewed_documents_sha256", table_name="reviewed_documents")
    op.drop_table("reviewed_documents")
    op.drop_index("ix_request_actions_rights_request_id", table_name="request_actions")
    op.drop_table("request_actions")
    op.drop_index("ix_consent_propagations_consent_event_id", table_name="consent_propagations")
    op.drop_table("consent_propagations")
    op.drop_column("rights_requests", "exception_reason")
    op.drop_column("rights_requests", "decision")
    op.drop_column("activities", "includes_children_data")
    op.drop_column("activities", "deletion_method")
    op.drop_column("activities", "retention_trigger")
    op.drop_column("activities", "transfer_locations")
    op.drop_column("activities", "collection_sources")
    op.drop_column("activities", "data_subject_groups")
