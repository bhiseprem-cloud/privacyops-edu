"""Persist transparent, versioned privacy risk assessments."""

from alembic import op
import sqlalchemy as sa

revision = "0004_risk_assessments"
down_revision = "0003_workflow_expansion"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "risk_assessments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("activity_id", sa.Integer(), sa.ForeignKey("activities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("methodology_version", sa.String(40), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(16), nullable=False),
        sa.Column("confidence", sa.String(16), nullable=False),
        sa.Column("inputs", sa.JSON(), nullable=False),
        sa.Column("factors", sa.JSON(), nullable=False),
        sa.Column("limitations", sa.JSON(), nullable=False),
        sa.Column("evaluated_by", sa.String(254), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_risk_assessments_activity_id", "risk_assessments", ["activity_id"])
    op.create_index("ix_risk_assessments_category", "risk_assessments", ["category"])


def downgrade():
    op.drop_index("ix_risk_assessments_category", table_name="risk_assessments")
    op.drop_index("ix_risk_assessments_activity_id", table_name="risk_assessments")
    op.drop_table("risk_assessments")
