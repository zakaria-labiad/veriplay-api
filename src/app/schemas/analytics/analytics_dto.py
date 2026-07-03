from datetime import date, datetime, timedelta

from app.common.enums import AttendanceStatus, Checkpoint, MatchStatus, ReviewStatus
from app.common.time import MATCH_TIMEZONE
from pydantic import BaseModel, Field, model_validator


def _dashboard_date_to() -> date:
    return datetime.now(MATCH_TIMEZONE).date()


def _dashboard_date_from() -> date:
    return _dashboard_date_to() - timedelta(days=29)


class AnalyticsDateRangeDto(BaseModel):
    date_from: date = Field(default_factory=_dashboard_date_from)
    date_to: date = Field(default_factory=_dashboard_date_to)

    @model_validator(mode="after")
    def validate_date_order(self) -> "AnalyticsDateRangeDto":
        if self.date_from > self.date_to:
            raise ValueError("date_from must be before or equal to date_to")
        return self


class AnalyticsPeriodDto(BaseModel):
    date_from: date
    date_to: date


class DashboardSummaryDto(BaseModel):
    played_matches: int
    expected_checkpoints: int
    submitted_checkpoints: int
    attendance_completion_rate: float
    evidence_concerns: int
    evidence_concern_rate: float
    pending_reviews: int
    urgent_reviews: int
    matches_needing_setup: int


class ClubSnapshotDto(BaseModel):
    active_players: int
    active_managers: int


class MatchCompletionDto(BaseModel):
    match_id: int
    opponent: str
    date: date
    manager_name: str | None
    assigned_players: int
    start_completed: int
    middle_completed: int
    end_completed: int
    start_rate: float
    middle_rate: float
    end_rate: float
    overall_rate: float


class ValidationTrendDto(BaseModel):
    date: date
    valid: int
    suspicious: int
    rejected: int


class CheckpointCompletionDto(BaseModel):
    checkpoint: Checkpoint
    expected: int
    completed: int
    missing: int
    completion_rate: float


class ReviewBreakdownDto(BaseModel):
    status: ReviewStatus
    count: int
    percentage: float


class ReviewQueueItemDto(BaseModel):
    attendance_id: int
    player_id: int
    player_name: str
    match_id: int
    opponent: str
    checkpoint: Checkpoint
    validation_status: AttendanceStatus
    timestamp: datetime
    calculated_distance: float


class UpcomingMatchDto(BaseModel):
    match_id: int
    opponent: str
    date: date
    start_time: str
    end_time: str
    status: MatchStatus
    manager_id: int | None
    manager_name: str | None
    active_players: int
    readiness_issues: list[str]


class PlayerAttentionDto(BaseModel):
    player_id: int
    player_name: str
    expected_checkpoints: int
    submitted_checkpoints: int
    completion_rate: float
    evidence_concerns: int
    pending_reviews: int
    last_attendance_at: datetime | None


class AdminDashboardResponseDto(BaseModel):
    generated_at: datetime
    period: AnalyticsPeriodDto
    summary: DashboardSummaryDto
    club_snapshot: ClubSnapshotDto
    match_completion: list[MatchCompletionDto]
    validation_trend: list[ValidationTrendDto]
    checkpoint_completion: list[CheckpointCompletionDto]
    review_breakdown: list[ReviewBreakdownDto]
    review_queue: list[ReviewQueueItemDto]
    upcoming_matches: list[UpcomingMatchDto]
    players_needing_attention: list[PlayerAttentionDto]
