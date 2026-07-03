"""Allow corrected attendance after evidence is voided.

Revision ID: 0005_active_attendance_uniqueness
Revises: 0004_retention_media_review_policy
Create Date: 2026-06-28
"""

import sqlalchemy as sa
from alembic import op

revision = "0005_active_attendance_uniqueness"
down_revision = "0004_retention_media_review_policy"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("attendance_records") as batch_op:
        batch_op.drop_constraint(
            "uq_attendance_match_player_checkpoint",
            type_="unique",
        )
    op.create_index(
        "uq_attendance_match_player_checkpoint",
        "attendance_records",
        ["match_id", "player_id", "checkpoint"],
        unique=True,
        sqlite_where=sa.text("voided_at IS NULL"),
        postgresql_where=sa.text("voided_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_attendance_match_player_checkpoint",
        table_name="attendance_records",
    )
    with op.batch_alter_table("attendance_records") as batch_op:
        batch_op.create_unique_constraint(
            "uq_attendance_match_player_checkpoint",
            ["match_id", "player_id", "checkpoint"],
        )
