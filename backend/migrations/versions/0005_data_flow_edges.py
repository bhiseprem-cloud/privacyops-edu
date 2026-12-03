"""Persist directed system-to-system data-flow mappings."""

from alembic import op
import sqlalchemy as sa

revision = "0005_data_flow_edges"
down_revision = "0004_risk_assessments"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "data_flow_edges",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_system_id", sa.Integer(), sa.ForeignKey("systems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("destination_system_id", sa.Integer(), sa.ForeignKey("systems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("activity_id", sa.Integer(), sa.ForeignKey("activities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("data_categories", sa.JSON(), nullable=False),
        sa.Column("purpose", sa.Text(), nullable=False, server_default=""),
        sa.Column("recipient", sa.String(180), nullable=False, server_default=""),
        sa.Column("safeguards", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_external", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("source_system_id <> destination_system_id", name="ck_flow_distinct_systems"),
    )
    op.create_index("ix_data_flow_edges_source_system_id", "data_flow_edges", ["source_system_id"])
    op.create_index("ix_data_flow_edges_destination_system_id", "data_flow_edges", ["destination_system_id"])
    op.create_index("ix_data_flow_edges_activity_id", "data_flow_edges", ["activity_id"])
    op.create_index("ix_data_flow_edges_is_external", "data_flow_edges", ["is_external"])


def downgrade():
    op.drop_index("ix_data_flow_edges_is_external", table_name="data_flow_edges")
    op.drop_index("ix_data_flow_edges_activity_id", table_name="data_flow_edges")
    op.drop_index("ix_data_flow_edges_destination_system_id", table_name="data_flow_edges")
    op.drop_index("ix_data_flow_edges_source_system_id", table_name="data_flow_edges")
    op.drop_table("data_flow_edges")
