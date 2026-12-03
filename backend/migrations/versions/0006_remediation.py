"""Add approval-controlled remediation tasks and evidence metadata."""

from alembic import op
import sqlalchemy as sa

revision = "0006_remediation"
down_revision = "0005_data_flow_edges"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "remediation_tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("assessment_id", sa.Integer(), sa.ForeignKey("assessments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("rule_id", sa.String(60), nullable=False, server_default=""),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("assignee", sa.String(254), nullable=False, server_default="Unassigned"),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("priority", sa.String(16), nullable=False, server_default="MEDIUM"),
        sa.Column("status", sa.String(24), nullable=False, server_default="OPEN"),
        sa.Column("created_by", sa.String(254), nullable=False),
        sa.Column("reviewer_comment", sa.Text(), nullable=False, server_default=""),
        sa.Column("history", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("assessment_id", "rule_id", name="uq_remediation_assessment_rule"),
    )
    op.create_index("ix_remediation_tasks_assessment_id", "remediation_tasks", ["assessment_id"])
    op.create_index("ix_remediation_tasks_due_date", "remediation_tasks", ["due_date"])
    op.create_index("ix_remediation_tasks_status", "remediation_tasks", ["status"])
    op.create_table(
        "remediation_evidence",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("task_id", sa.Integer(), sa.ForeignKey("remediation_tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("filename", sa.String(180), nullable=False),
        sa.Column("media_type", sa.String(100), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False),
        sa.Column("uploaded_by", sa.String(254), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_remediation_evidence_task_id", "remediation_evidence", ["task_id"])
    op.create_index("ix_remediation_evidence_sha256", "remediation_evidence", ["sha256"])


def downgrade():
    op.drop_index("ix_remediation_evidence_sha256", table_name="remediation_evidence")
    op.drop_index("ix_remediation_evidence_task_id", table_name="remediation_evidence")
    op.drop_table("remediation_evidence")
    op.drop_index("ix_remediation_tasks_status", table_name="remediation_tasks")
    op.drop_index("ix_remediation_tasks_due_date", table_name="remediation_tasks")
    op.drop_index("ix_remediation_tasks_assessment_id", table_name="remediation_tasks")
    op.drop_table("remediation_tasks")
