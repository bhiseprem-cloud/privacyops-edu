"""Record reviewer applicability decisions separately from future-effective rules."""

from alembic import op
import sqlalchemy as sa

revision = "0002_activity_applicability"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("activities")}
    if "applicability_decision" not in columns:
        op.add_column(
            "activities",
            sa.Column(
                "applicability_decision",
                sa.String(24),
                nullable=False,
                server_default="NOT_REVIEWED",
            ),
        )
    if "applicability_note" not in columns:
        op.add_column(
            "activities",
            sa.Column("applicability_note", sa.Text(), nullable=False, server_default=""),
        )


def downgrade():
    op.drop_column("activities", "applicability_note")
    op.drop_column("activities", "applicability_decision")
