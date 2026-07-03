from datetime import UTC, date, datetime, time

import pytest
from app.common.dates import parse_date_input
from app.common.enums import MatchStatus
from app.common.time import (
    attendance_window_buffer_minutes,
    default_middle_window_closes,
    default_middle_window_opens,
    match_status_for,
    start_checkpoint_earliest_open_offset_minutes,
)
from app.schemas.matches.matches_dto import MatchCreateDto, MatchResponseDto
from pydantic import ValidationError


def match_payload(date_value: str) -> dict[str, object]:
    return {
        "opponent": "Example FC",
        "date": date_value,
        "start_time": "18:00",
        "end_time": "20:00",
        "latitude": 33.5731,
        "longitude": -7.5898,
    }


def test_match_schema_accepts_display_date_input() -> None:
    payload = MatchCreateDto.model_validate(match_payload("22/06/2026"))

    assert payload.date == date(2026, 6, 22)


def test_match_schema_accepts_iso_date_input() -> None:
    payload = MatchCreateDto.model_validate(match_payload("2026-06-22"))

    assert payload.date == date(2026, 6, 22)


def test_match_schema_rejects_ambiguous_us_date_input() -> None:
    with pytest.raises(ValidationError, match="Date must use DD/MM/YYYY or YYYY-MM-DD"):
        MatchCreateDto.model_validate(match_payload("06/22/2026"))


def test_date_parser_preserves_legacy_iso_datetime_clients() -> None:
    assert parse_date_input("2026-06-22T23:30:00Z") == date(2026, 6, 22)


def test_match_response_serializes_date_as_iso() -> None:
    response = MatchResponseDto(
        id=1,
        opponent="Example FC",
        status=MatchStatus.NOT_YET,
        date=date(2026, 6, 22),
        start_time=time(18, 0),
        end_time=time(20, 0),
        latitude=33.5731,
        longitude=-7.5898,
        zone_radius_meters=100,
        attendance_buffer_minutes=10,
        manager=None,
        players=[],
        windows={
            "start": {
                "opens": start_checkpoint_earliest_open_offset_minutes(),
                "closes": attendance_window_buffer_minutes(),
            },
            "middle": {
                "opens": default_middle_window_opens(),
                "closes": default_middle_window_closes(),
            },
            "end": {
                "opens": start_checkpoint_earliest_open_offset_minutes(),
                "closes": attendance_window_buffer_minutes(),
            },
        },
        created_at="2026-06-22T12:00:00Z",
    )

    assert response.model_dump(mode="json")["date"] == "2026-06-22"
    assert response.model_dump(mode="json")["status"] == "Not yet"


def test_match_status_follows_match_time_boundaries() -> None:
    match_date = date(2026, 6, 22)
    start_time = time(18, 0)
    end_time = time(20, 0)

    assert (
        match_status_for(
            match_date,
            start_time,
            end_time,
            now=datetime(2026, 6, 22, 16, 59, tzinfo=UTC),
        )
        == MatchStatus.NOT_YET
    )
    assert (
        match_status_for(
            match_date,
            start_time,
            end_time,
            now=datetime(2026, 6, 22, 17, 0, tzinfo=UTC),
        )
        == MatchStatus.IN_PROGRESS
    )
    assert (
        match_status_for(
            match_date,
            start_time,
            end_time,
            now=datetime(2026, 6, 22, 17, 0, tzinfo=UTC),
        )
        == MatchStatus.IN_PROGRESS
    )
    assert (
        match_status_for(
            match_date,
            start_time,
            end_time,
            now=datetime(2026, 6, 22, 19, 0, tzinfo=UTC),
        )
        == MatchStatus.PLAYED
    )
