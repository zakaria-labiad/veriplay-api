from datetime import UTC, date, datetime, time, timedelta, timezone

from app.common.enums import MatchStatus

MATCH_TIMEZONE = timezone(timedelta(hours=1), "Africa/Casablanca")


def attendance_window_buffer_minutes() -> int:
    return 10


def start_checkpoint_earliest_open_offset_minutes() -> int:
    return -attendance_window_buffer_minutes()


def default_middle_window_opens() -> int:
    return 45 - attendance_window_buffer_minutes()


def default_middle_window_closes() -> int:
    return 45 + attendance_window_buffer_minutes()


def combine_match_datetime(match_date: date, match_time: time) -> datetime:
    return datetime.combine(match_date, match_time, tzinfo=MATCH_TIMEZONE).astimezone(UTC)


def match_status_for(
    match_date: date, start_time: time, end_time: time, now: datetime | None = None
) -> MatchStatus:
    current_time = now or datetime.now(UTC)
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=UTC)

    start_at = combine_match_datetime(match_date, start_time)
    end_at = combine_match_datetime(match_date, end_time)

    if current_time < start_at:
        return MatchStatus.NOT_YET
    if current_time < end_at:
        return MatchStatus.IN_PROGRESS
    return MatchStatus.PLAYED


def window_bounds(
    start_at: datetime,
    opens_offset_minutes: int,
    closes_offset_minutes: int,
) -> tuple[datetime, datetime]:
    return (
        start_at + timedelta(minutes=opens_offset_minutes),
        start_at + timedelta(minutes=closes_offset_minutes),
    )


def match_midpoint_offset_minutes(start_time: time, end_time: time) -> int:
    reference_date = date(2000, 1, 1)
    start_at = datetime.combine(reference_date, start_time)
    end_at = datetime.combine(reference_date, end_time)
    return int((end_at - start_at).total_seconds() // 120)
