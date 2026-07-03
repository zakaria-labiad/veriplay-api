from datetime import datetime

from app.common.enums import AttendanceStatus, Checkpoint, ReviewStatus
from app.schemas.media.media_dto import MediaResponseDto
from app.schemas.users.users_dto import UserResponseDto
from pydantic import BaseModel, Field, model_validator


class AttendanceConfirmDto(BaseModel):
    qr_token: str = Field(min_length=20)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class AttendanceResponseDto(BaseModel):
    id: int
    match_id: int
    match_opponent: str
    player: UserResponseDto
    checkpoint: Checkpoint
    media: MediaResponseDto | None
    latitude: float
    longitude: float
    calculated_distance: float
    timestamp: datetime
    validation_status: AttendanceStatus
    rejection_reason: str | None
    review_status: ReviewStatus
    review_note: str | None
    reviewed_at: datetime | None
    voided_at: datetime | None
    void_reason: str | None


class AttendanceReviewDto(BaseModel):
    review_status: ReviewStatus
    review_note: str | None = Field(default=None, max_length=2_000)

    @model_validator(mode="after")
    def validate_decision(self) -> "AttendanceReviewDto":
        if self.review_status == ReviewStatus.PENDING:
            raise ValueError("Review status must be Approved or Rejected")
        if self.review_status == ReviewStatus.REJECTED and not (
            self.review_note and self.review_note.strip()
        ):
            raise ValueError("A review note is required when attendance is rejected")
        return self


class AttendanceVoidDto(BaseModel):
    reason: str = Field(min_length=3, max_length=2_000)


class AttendanceSummaryDto(BaseModel):
    player: UserResponseDto
    start: AttendanceResponseDto | None
    middle: AttendanceResponseDto | None
    end: AttendanceResponseDto | None


class PlayerAttendanceDto(BaseModel):
    start: AttendanceResponseDto | None
    middle: AttendanceResponseDto | None
    end: AttendanceResponseDto | None
