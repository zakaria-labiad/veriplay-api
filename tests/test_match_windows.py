from datetime import UTC, date, datetime, time, timedelta
from types import SimpleNamespace

from app.common.enums import Checkpoint
from app.common.time import attendance_window_buffer_minutes
from app.validators.matches.matches_validator import matches_validator


def test_start_checkpoint_uses_match_buffer_around_kickoff() -> None:
    buffer = attendance_window_buffer_minutes()
    match = SimpleNamespace(
        date=date(2026, 6, 22),
        start_time=time(18, 0),
        end_time=time(20, 0),
        attendance_buffer_minutes=buffer,
    )

    assert not matches_validator.is_inside_checkpoint_window(
        match,
        Checkpoint.START,
        datetime(2026, 6, 22, 17, 0, tzinfo=UTC) - timedelta(minutes=buffer, seconds=1),
    )
    assert matches_validator.is_inside_checkpoint_window(
        match,
        Checkpoint.START,
        datetime(2026, 6, 22, 17, 0, tzinfo=UTC) - timedelta(minutes=buffer),
    )


def test_middle_checkpoint_uses_match_midpoint() -> None:
    match = SimpleNamespace(
        date=date(2026, 6, 22),
        start_time=time(18, 0),
        end_time=time(20, 0),
        attendance_buffer_minutes=10,
    )

    assert matches_validator.is_inside_checkpoint_window(
        match,
        Checkpoint.MIDDLE,
        datetime(2026, 6, 22, 18, 0, tzinfo=UTC),
    )
