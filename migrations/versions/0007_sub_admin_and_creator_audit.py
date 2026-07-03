"""Add sub-admin support and creator audit metadata.

Revision ID: 0007_sub_admin_and_creator_audit
Revises: 0006_unique_player_profile_photo
"""

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0007_sub_admin_and_creator_audit"
down_revision: str | None = "0006_unique_player_profile_photo"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    roles = sa.table(
        "roles",
        sa.column("name", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        roles,
        [{"name": "SubAdmin", "created_at": datetime.now(UTC)}],
    )

    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("created_by_user_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_users_created_by_user_id_users",
            "users",
            ["created_by_user_id"],
            ["id"],
        )
        batch_op.create_index(
            "ix_users_created_by_user_id",
            ["created_by_user_id"],
            unique=False,
        )

    with op.batch_alter_table("matches") as batch_op:
        batch_op.add_column(sa.Column("created_by_user_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_matches_created_by_user_id_users",
            "users",
            ["created_by_user_id"],
            ["id"],
        )
        batch_op.create_index(
            "ix_matches_created_by_user_id",
            ["created_by_user_id"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("matches") as batch_op:
        batch_op.drop_index("ix_matches_created_by_user_id")
        batch_op.drop_constraint(
            "fk_matches_created_by_user_id_users",
            type_="foreignkey",
        )
        batch_op.drop_column("created_by_user_id")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_created_by_user_id")
        batch_op.drop_constraint(
            "fk_users_created_by_user_id_users",
            type_="foreignkey",
        )
        batch_op.drop_column("created_by_user_id")

    op.execute(sa.text("DELETE FROM roles WHERE name = 'SubAdmin'"))
