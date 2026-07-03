"""Add retention, media, review, and fixed match policy fields.

Revision ID: 0004_retention_media_review_policy
Revises: 0003_attendance_window_defaults
Create Date: 2026-06-28
"""

from datetime import datetime
from pathlib import Path
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision = "0004_retention_media_review_policy"
down_revision = "0003_attendance_window_defaults"
branch_labels = None
depends_on = None


def upgrade() -> None:
    review_status_enum = sa.Enum("PENDING", "APPROVED", "REJECTED", name="reviewstatus")
    review_status_enum.create(op.get_bind(), checkfirst=True)

    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("phone_number", sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column("address", sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("deleted_by_user_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("delete_reason", sa.String(length=500), nullable=True))
        batch_op.create_foreign_key(
            "fk_users_deleted_by_user_id_users",
            "users",
            ["deleted_by_user_id"],
            ["id"],
        )
        batch_op.create_index("ix_users_deleted_at", ["deleted_at"])
        batch_op.create_index("ix_users_deleted_by_user_id", ["deleted_by_user_id"])

    with op.batch_alter_table("matches") as batch_op:
        batch_op.add_column(
            sa.Column(
                "zone_radius_meters",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("100"),
            )
        )
        batch_op.add_column(
            sa.Column(
                "attendance_buffer_minutes",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("10"),
            )
        )
        batch_op.add_column(sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("deleted_by_user_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("delete_reason", sa.String(length=500), nullable=True))

    op.execute(sa.text("UPDATE matches SET zone_radius_meters = zone_radius"))

    with op.batch_alter_table("matches") as batch_op:
        batch_op.drop_column("zone_radius")
        batch_op.drop_column("start_window_opens")
        batch_op.drop_column("start_window_closes")
        batch_op.drop_column("middle_window_opens")
        batch_op.drop_column("middle_window_closes")
        batch_op.drop_column("end_window_opens")
        batch_op.drop_column("end_window_closes")
        batch_op.create_foreign_key(
            "fk_matches_deleted_by_user_id_users",
            "users",
            ["deleted_by_user_id"],
            ["id"],
        )
        batch_op.create_index("ix_matches_deleted_at", ["deleted_at"])
        batch_op.create_index("ix_matches_deleted_by_user_id", ["deleted_by_user_id"])

    with op.batch_alter_table("match_players") as batch_op:
        batch_op.add_column(sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("removed_by_user_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_match_players_removed_by_user_id_users",
            "users",
            ["removed_by_user_id"],
            ["id"],
        )
        batch_op.create_index("ix_match_players_removed_at", ["removed_at"])
        batch_op.create_index("ix_match_players_removed_by_user_id", ["removed_by_user_id"])

    with op.batch_alter_table("attendance_records") as batch_op:
        batch_op.alter_column(
            "photo_path",
            existing_type=sa.String(length=500),
            nullable=True,
        )
        batch_op.add_column(
            sa.Column(
                "review_status",
                review_status_enum,
                nullable=False,
                server_default="PENDING",
            )
        )
        batch_op.add_column(sa.Column("review_note", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("reviewed_by_user_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("voided_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("voided_by_user_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("void_reason", sa.Text(), nullable=True))
        batch_op.create_foreign_key(
            "fk_attendance_reviewed_by_user_id_users",
            "users",
            ["reviewed_by_user_id"],
            ["id"],
        )
        batch_op.create_foreign_key(
            "fk_attendance_voided_by_user_id_users",
            "users",
            ["voided_by_user_id"],
            ["id"],
        )
        batch_op.create_check_constraint(
            "ck_attendance_rejected_review_note",
            "review_status != 'REJECTED' OR "
            "(review_note IS NOT NULL AND length(trim(review_note)) > 0)",
        )
        batch_op.create_index("ix_attendance_records_review_status", ["review_status"])
        batch_op.create_index(
            "ix_attendance_records_reviewed_by_user_id", ["reviewed_by_user_id"]
        )
        batch_op.create_index("ix_attendance_records_voided_at", ["voided_at"])
        batch_op.create_index(
            "ix_attendance_records_voided_by_user_id", ["voided_by_user_id"]
        )

    op.create_table(
        "media",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("model_type", sa.String(length=40), nullable=False),
        sa.Column("model_id", sa.Integer(), nullable=False),
        sa.Column("collection_name", sa.String(length=120), nullable=False),
        sa.Column("original_file_name", sa.String(length=255), nullable=False),
        sa.Column("stored_file_name", sa.String(length=255), nullable=False),
        sa.Column("relative_path", sa.String(length=500), nullable=False),
        sa.Column("mime_type", sa.String(length=120), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=True),
        sa.Column("uuid", sa.String(length=36), nullable=False),
        sa.Column("disk", sa.String(length=40), nullable=False),
        sa.Column("order_column", sa.Integer(), nullable=True),
        sa.Column("uploaded_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by_user_id", sa.Integer(), nullable=True),
        sa.Column("delete_reason", sa.String(length=500), nullable=True),
        sa.CheckConstraint(
            "model_type IN ('attendance_record', 'user', 'match')",
            name="ck_media_model_type",
        ),
        sa.ForeignKeyConstraint(["uploaded_by_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["deleted_by_user_id"], ["users.id"]),
        sa.UniqueConstraint("relative_path"),
        sa.UniqueConstraint("uuid"),
    )
    op.create_index("ix_media_uuid", "media", ["uuid"])
    op.create_index("ix_media_sha256", "media", ["sha256"])
    op.create_index("ix_media_uploaded_by_user_id", "media", ["uploaded_by_user_id"])
    op.create_index("ix_media_deleted_at", "media", ["deleted_at"])
    op.create_index("ix_media_deleted_by_user_id", "media", ["deleted_by_user_id"])
    op.create_index(
        "ix_media_owner_collection_active",
        "media",
        ["model_type", "model_id", "collection_name", "deleted_at"],
    )

    media_table = sa.table(
        "media",
        sa.column("model_type", sa.String()),
        sa.column("model_id", sa.Integer()),
        sa.column("collection_name", sa.String()),
        sa.column("original_file_name", sa.String()),
        sa.column("stored_file_name", sa.String()),
        sa.column("relative_path", sa.String()),
        sa.column("mime_type", sa.String()),
        sa.column("size_bytes", sa.BigInteger()),
        sa.column("sha256", sa.String()),
        sa.column("uuid", sa.String()),
        sa.column("disk", sa.String()),
        sa.column("order_column", sa.Integer()),
        sa.column("uploaded_by_user_id", sa.Integer()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
        sa.column("deleted_at", sa.DateTime(timezone=True)),
        sa.column("deleted_by_user_id", sa.Integer()),
        sa.column("delete_reason", sa.String()),
    )
    rows = op.get_bind().execute(
        sa.text(
            "SELECT id, player_id, photo_path, timestamp "
            "FROM attendance_records WHERE photo_path IS NOT NULL"
        )
    )
    for row in rows.mappings():
        file_name = Path(row["photo_path"]).name or "legacy-photo"
        timestamp = row["timestamp"]
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        op.bulk_insert(
            media_table,
            [
                {
                    "model_type": "attendance_record",
                    "model_id": row["id"],
                    "collection_name": "attendance_photo",
                    "original_file_name": file_name,
                    "stored_file_name": file_name,
                    "relative_path": row["photo_path"],
                    "mime_type": "application/octet-stream",
                    "size_bytes": 0,
                    "sha256": None,
                    "uuid": str(uuid4()),
                    "disk": "legacy",
                    "order_column": 0,
                    "uploaded_by_user_id": row["player_id"],
                    "created_at": timestamp,
                    "updated_at": timestamp,
                    "deleted_at": None,
                    "deleted_by_user_id": None,
                    "delete_reason": None,
                }
            ],
        )


def downgrade() -> None:
    op.execute(
        sa.text(
            """
            UPDATE attendance_records
            SET photo_path = COALESCE(
                (
                    SELECT media.relative_path
                    FROM media
                    WHERE media.model_type = 'attendance_record'
                      AND media.model_id = attendance_records.id
                      AND media.collection_name = 'attendance_photo'
                    ORDER BY media.order_column, media.created_at
                    LIMIT 1
                ),
                'legacy-missing/' || attendance_records.id
            )
            WHERE photo_path IS NULL
            """
        )
    )
    op.drop_table("media")

    op.drop_index(
        "ix_attendance_records_voided_by_user_id",
        table_name="attendance_records",
    )
    op.drop_index("ix_attendance_records_voided_at", table_name="attendance_records")
    op.drop_index(
        "ix_attendance_records_reviewed_by_user_id",
        table_name="attendance_records",
    )
    op.drop_index(
        "ix_attendance_records_review_status",
        table_name="attendance_records",
    )
    with op.batch_alter_table("attendance_records") as batch_op:
        batch_op.drop_constraint(
            "ck_attendance_rejected_review_note",
            type_="check",
        )
        batch_op.drop_column("void_reason")
        batch_op.drop_column("voided_by_user_id")
        batch_op.drop_column("voided_at")
        batch_op.drop_column("reviewed_at")
        batch_op.drop_column("reviewed_by_user_id")
        batch_op.drop_column("review_note")
        batch_op.drop_column("review_status")
        batch_op.alter_column(
            "photo_path",
            existing_type=sa.String(length=500),
            nullable=False,
        )

    op.drop_index("ix_match_players_removed_by_user_id", table_name="match_players")
    op.drop_index("ix_match_players_removed_at", table_name="match_players")
    with op.batch_alter_table("match_players") as batch_op:
        batch_op.drop_column("removed_by_user_id")
        batch_op.drop_column("removed_at")

    op.drop_index("ix_matches_deleted_by_user_id", table_name="matches")
    op.drop_index("ix_matches_deleted_at", table_name="matches")
    with op.batch_alter_table("matches") as batch_op:
        batch_op.add_column(
            sa.Column("zone_radius", sa.Integer(), nullable=False, server_default="100")
        )
        batch_op.add_column(
            sa.Column("start_window_opens", sa.Integer(), nullable=False, server_default="-10")
        )
        batch_op.add_column(
            sa.Column("start_window_closes", sa.Integer(), nullable=False, server_default="10")
        )
        batch_op.add_column(
            sa.Column("middle_window_opens", sa.Integer(), nullable=False, server_default="35")
        )
        batch_op.add_column(
            sa.Column("middle_window_closes", sa.Integer(), nullable=False, server_default="55")
        )
        batch_op.add_column(
            sa.Column("end_window_opens", sa.Integer(), nullable=False, server_default="-10")
        )
        batch_op.add_column(
            sa.Column("end_window_closes", sa.Integer(), nullable=False, server_default="10")
        )

    op.execute(sa.text("UPDATE matches SET zone_radius = zone_radius_meters"))

    with op.batch_alter_table("matches") as batch_op:
        batch_op.drop_column("delete_reason")
        batch_op.drop_column("deleted_by_user_id")
        batch_op.drop_column("deleted_at")
        batch_op.drop_column("attendance_buffer_minutes")
        batch_op.drop_column("zone_radius_meters")

    op.drop_index("ix_users_deleted_by_user_id", table_name="users")
    op.drop_index("ix_users_deleted_at", table_name="users")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("delete_reason")
        batch_op.drop_column("deleted_by_user_id")
        batch_op.drop_column("deleted_at")
        batch_op.drop_column("address")
        batch_op.drop_column("phone_number")

    sa.Enum(name="reviewstatus").drop(op.get_bind(), checkfirst=True)
