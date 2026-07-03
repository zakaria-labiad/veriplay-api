"""Align default attendance confirmation windows.

Revision ID: 0003_attendance_window_defaults
Revises: 0002_match_date_to_date
Create Date: 2026-06-26
"""

import sqlalchemy as sa
from alembic import op
from app.common.time import (
    attendance_window_buffer_minutes,
    default_middle_window_closes,
    default_middle_window_opens,
    start_checkpoint_earliest_open_offset_minutes,
)

revision = "0003_attendance_window_defaults"
down_revision = "0002_match_date_to_date"
branch_labels = None
depends_on = None


def upgrade() -> None:
    buffer = attendance_window_buffer_minutes()
    start_opens = start_checkpoint_earliest_open_offset_minutes()
    middle_opens = default_middle_window_opens()
    middle_closes = default_middle_window_closes()

    op.execute(
        sa.text(
            """
            UPDATE matches
            SET start_window_opens = :start_opens
            WHERE start_window_opens = -15
              AND start_window_closes = :buffer
            """
        ).bindparams(start_opens=start_opens, buffer=buffer)
    )
    op.execute(
        sa.text(
            """
            UPDATE matches
            SET middle_window_opens = :middle_opens,
                middle_window_closes = :middle_closes
            WHERE middle_window_opens = 40
              AND middle_window_closes = 55
            """
        ).bindparams(middle_opens=middle_opens, middle_closes=middle_closes)
    )
    op.execute(
        sa.text(
            """
            UPDATE matches
            SET end_window_opens = :start_opens,
                end_window_closes = :buffer
            WHERE end_window_opens = -10
              AND end_window_closes = 15
            """
        ).bindparams(start_opens=start_opens, buffer=buffer)
    )


def downgrade() -> None:
    buffer = attendance_window_buffer_minutes()
    start_opens = start_checkpoint_earliest_open_offset_minutes()
    middle_opens = default_middle_window_opens()
    middle_closes = default_middle_window_closes()

    op.execute(
        sa.text(
            """
            UPDATE matches
            SET start_window_opens = -15
            WHERE start_window_opens = :start_opens
              AND start_window_closes = :buffer
            """
        ).bindparams(start_opens=start_opens, buffer=buffer)
    )
    op.execute(
        sa.text(
            """
            UPDATE matches
            SET middle_window_opens = 40,
                middle_window_closes = 55
            WHERE middle_window_opens = :middle_opens
              AND middle_window_closes = :middle_closes
            """
        ).bindparams(middle_opens=middle_opens, middle_closes=middle_closes)
    )
    op.execute(
        sa.text(
            """
            UPDATE matches
            SET end_window_opens = -10,
                end_window_closes = 15
            WHERE end_window_opens = :start_opens
              AND end_window_closes = :buffer
            """
        ).bindparams(start_opens=start_opens, buffer=buffer)
    )
