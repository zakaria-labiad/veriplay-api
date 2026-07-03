"""Store match calendar dates as DATE values.

Revision ID: 0002_match_date_to_date
Revises: 0001_initial_schema
Create Date: 2026-06-22
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_match_date_to_date"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name

    op.drop_index("ix_matches_date", table_name="matches")
    if dialect == "sqlite":
        op.add_column("matches", sa.Column("date_value", sa.Date(), nullable=True))
        op.execute(
            sa.text(
                """
                UPDATE matches
                SET date_value = CASE
                    WHEN date LIKE '__/__/____%' THEN
                        substr(date, 7, 4) || '-' || substr(date, 1, 2) || '-' || substr(date, 4, 2)
                    ELSE substr(date, 1, 10)
                END
                """
            )
        )
        with op.batch_alter_table("matches") as batch_op:
            batch_op.drop_column("date")
            batch_op.alter_column(
                "date_value",
                new_column_name="date",
                existing_type=sa.Date(),
                nullable=False,
            )
    else:
        op.alter_column(
            "matches",
            "date",
            existing_type=sa.DateTime(timezone=True),
            type_=sa.Date(),
            nullable=False,
            postgresql_using="date::date",
        )
    op.create_index("ix_matches_date", "matches", ["date"])


def downgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name

    op.drop_index("ix_matches_date", table_name="matches")
    if dialect == "sqlite":
        op.add_column("matches", sa.Column("date_value", sa.DateTime(), nullable=True))
        op.execute(sa.text("UPDATE matches SET date_value = date || ' 00:00:00'"))
        with op.batch_alter_table("matches") as batch_op:
            batch_op.drop_column("date")
            batch_op.alter_column(
                "date_value",
                new_column_name="date",
                existing_type=sa.DateTime(),
                nullable=False,
            )
    else:
        op.alter_column(
            "matches",
            "date",
            existing_type=sa.Date(),
            type_=sa.DateTime(timezone=True),
            nullable=False,
            postgresql_using="date::timestamp",
        )
    op.create_index("ix_matches_date", "matches", ["date"])
