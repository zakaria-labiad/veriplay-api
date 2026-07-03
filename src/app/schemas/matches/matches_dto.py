from datetime import date, datetime, time
from typing import Annotated

from app.common.dates import parse_date_input
from app.common.enums import Checkpoint, MatchStatus
from app.schemas.attendance.attendance_dto import PlayerAttendanceDto
from app.schemas.users.users_dto import UserResponseDto
from pydantic import BaseModel, BeforeValidator, Field

MatchDate = Annotated[date, BeforeValidator(parse_date_input)]


class AttendanceWindowDto(BaseModel):
    opens: int
    closes: int


class MatchWindowsDto(BaseModel):
    start: AttendanceWindowDto
    middle: AttendanceWindowDto
    end: AttendanceWindowDto


class MatchCreateDto(BaseModel):
    opponent: str = Field(min_length=2, max_length=160)
    date: MatchDate
    start_time: time
    end_time: time
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    manager_id: int | None = None


class MatchUpdateDto(BaseModel):
    opponent: str | None = Field(default=None, min_length=2, max_length=160)
    date: MatchDate | None = None
    start_time: time | None = None
    end_time: time | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    manager_id: int | None = None


class MatchAssignPlayersDto(BaseModel):
    player_ids: list[int]


class MatchResponseDto(BaseModel):
    id: int
    opponent: str
    status: MatchStatus
    date: date
    start_time: time
    end_time: time
    latitude: float
    longitude: float
    zone_radius_meters: int
    attendance_buffer_minutes: int
    manager: UserResponseDto | None
    players: list[UserResponseDto]
    windows: MatchWindowsDto
    created_at: datetime


class PlayerMatchResponseDto(BaseModel):
    match: MatchResponseDto
    attendance: PlayerAttendanceDto


class QrGenerateRequestDto(BaseModel):
    checkpoint: Checkpoint


class QrRevokeRequestDto(BaseModel):
    qr_token: str = Field(min_length=1)


class QrGenerateResponseDto(BaseModel):
    qr_token: str
    checkpoint: Checkpoint
    expires_at: datetime
