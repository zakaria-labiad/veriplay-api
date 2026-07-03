"""Initial attendance schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-06-17
"""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    checkpoint_enum = sa.Enum("START", "MIDDLE", "END", name="checkpoint")
    attendance_status_enum = sa.Enum("VALID", "SUSPICIOUS", "REJECTED", name="attendancestatus")
    checkpoint_enum.create(op.get_bind(), checkfirst=True)
    attendance_status_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_roles_name", "roles", ["name"])

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=160), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"]),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_role_id", "users", ["role_id"])

    op.create_table(
        "matches",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("opponent", sa.String(length=160), nullable=False),
        sa.Column("date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("zone_radius", sa.Integer(), nullable=False),
        sa.Column("manager_id", sa.Integer(), nullable=True),
        sa.Column("start_window_opens", sa.Integer(), nullable=False),
        sa.Column("start_window_closes", sa.Integer(), nullable=False),
        sa.Column("middle_window_opens", sa.Integer(), nullable=False),
        sa.Column("middle_window_closes", sa.Integer(), nullable=False),
        sa.Column("end_window_opens", sa.Integer(), nullable=False),
        sa.Column("end_window_closes", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["manager_id"], ["users.id"]),
    )
    op.create_index("ix_matches_date", "matches", ["date"])
    op.create_index("ix_matches_manager_id", "matches", ["manager_id"])

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"])
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])

    op.create_table(
        "match_players",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("match_id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"]),
        sa.ForeignKeyConstraint(["player_id"], ["users.id"]),
        sa.UniqueConstraint("match_id", "player_id", name="uq_match_players_match_player"),
    )
    op.create_index("ix_match_players_match_id", "match_players", ["match_id"])
    op.create_index("ix_match_players_player_id", "match_players", ["player_id"])

    op.create_table(
        "attendance_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("match_id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("checkpoint", checkpoint_enum, nullable=False),
        sa.Column("photo_path", sa.String(length=500), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("calculated_distance", sa.Float(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("validation_status", attendance_status_enum, nullable=False),
        sa.Column("rejection_reason", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"]),
        sa.ForeignKeyConstraint(["player_id"], ["users.id"]),
        sa.UniqueConstraint(
            "match_id",
            "player_id",
            "checkpoint",
            name="uq_attendance_match_player_checkpoint",
        ),
    )
    op.create_index("ix_attendance_records_match_id", "attendance_records", ["match_id"])
    op.create_index("ix_attendance_records_player_id", "attendance_records", ["player_id"])
    op.create_index("ix_attendance_records_timestamp", "attendance_records", ["timestamp"])


def downgrade() -> None:
    op.drop_table("attendance_records")
    op.drop_table("match_players")
    op.drop_table("refresh_tokens")
    op.drop_table("matches")
    op.drop_table("users")
    op.drop_table("roles")
    sa.Enum(name="attendancestatus").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="checkpoint").drop(op.get_bind(), checkfirst=True)
