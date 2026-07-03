from datetime import datetime

from app.common.enums import Checkpoint
from app.common.time import (
    combine_match_datetime,
    match_midpoint_offset_minutes,
    window_bounds,
)
from app.models.matches.matches import Match


class MatchValidator:
    def validate_time_order(self, start_at: datetime, end_at: datetime) -> None:
        if end_at <= start_at:
            raise ValueError("Match end time must be after start time")

    def checkpoint_window(self, match: Match, checkpoint: Checkpoint) -> tuple[datetime, datetime]:
        start_at = combine_match_datetime(match.date, match.start_time)
        buffer = match.attendance_buffer_minutes
        match checkpoint:
            case Checkpoint.START:
                return window_bounds(start_at, -buffer, buffer)
            case Checkpoint.MIDDLE:
                midpoint = match_midpoint_offset_minutes(match.start_time, match.end_time)
                return window_bounds(
                    start_at, midpoint - buffer, midpoint + buffer
                )
            case Checkpoint.END:
                end_at = combine_match_datetime(match.date, match.end_time)
                return window_bounds(end_at, -buffer, buffer)

    def is_inside_checkpoint_window(
        self, match: Match, checkpoint: Checkpoint, timestamp: datetime
    ) -> bool:
        opens_at, closes_at = self.checkpoint_window(match, checkpoint)
        return opens_at <= timestamp <= closes_at


matches_validator = MatchValidator()
