"""Ensure each user has at most one active profile photo.

Revision ID: 0006_unique_player_profile_photo
Revises: 0005_active_attendance_uniqueness
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_unique_player_profile_photo"
down_revision: str | None = "0005_active_attendance_uniqueness"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "uq_media_active_user_profile_photo",
        "media",
        ["model_type", "model_id", "collection_name"],
        unique=True,
        sqlite_where=sa.text(
            "deleted_at IS NULL AND model_type = 'user' "
            "AND collection_name = 'profile_photo'"
        ),
        postgresql_where=sa.text(
            "deleted_at IS NULL AND model_type = 'user' "
            "AND collection_name = 'profile_photo'"
        ),
    )


def downgrade() -> None:
    op.drop_index("uq_media_active_user_profile_photo", table_name="media")
