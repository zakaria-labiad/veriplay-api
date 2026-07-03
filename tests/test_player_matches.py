from datetime import UTC, date, datetime, time
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from app.common.enums import MatchStatus, RoleName
from app.common.time import (
    attendance_window_buffer_minutes,
    default_middle_window_closes,
    default_middle_window_opens,
    start_checkpoint_earliest_open_offset_minutes,
)
from app.schemas.attendance.attendance_dto import PlayerAttendanceDto
from app.schemas.matches.matches_dto import (
    MatchAssignPlayersDto,
    MatchCreateDto,
    MatchResponseDto,
    MatchUpdateDto,
)
from app.services.matches.matches_service import matches_service
from fastapi import HTTPException


def match_response(match_id: int) -> MatchResponseDto:
    return MatchResponseDto(
        id=match_id,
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
        created_at=datetime(2026, 6, 1, 12, 0, tzinfo=UTC),
    )


@pytest.mark.asyncio
async def test_list_for_player_returns_only_that_players_attendance(monkeypatch) -> None:
    player_id = 7
    player = SimpleNamespace(role=SimpleNamespace(name=RoleName.PLAYER.value))
    own_record = SimpleNamespace(id=1, player_id=player_id, voided_at=None)
    other_record = SimpleNamespace(id=2, player_id=8, voided_at=None)
    match = SimpleNamespace(id=11, attendance_records=[other_record, own_record])

    get_player = AsyncMock(return_value=player)
    list_matches = AsyncMock(return_value=[match])
    monkeypatch.setattr(
        "app.services.matches.matches_service.users_repo.get_by_id", get_player
    )
    monkeypatch.setattr(
        "app.services.matches.matches_service.matches_repo.list_for_player", list_matches
    )
    monkeypatch.setattr(
        "app.services.matches.matches_service.media_service.list_attendance_photos",
        AsyncMock(return_value={}),
    )
    monkeypatch.setattr(
        "app.services.matches.matches_service.matches_mapper.to_response",
        lambda current_match: match_response(current_match.id),
    )

    captured_records = []

    def map_attendance(records, _media):
        captured_records.extend(records)
        return PlayerAttendanceDto(start=None, middle=None, end=None)

    monkeypatch.setattr(
        "app.services.matches.matches_service.attendance_mapper.to_player_attendance",
        map_attendance,
    )

    result = await matches_service.list_for_player(SimpleNamespace(), player_id)

    assert len(result) == 1
    assert result[0].match.id == match.id
    assert captured_records == [own_record]
    get_player.assert_awaited_once()
    list_matches.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_match_assigns_all_players_by_default(monkeypatch) -> None:
    payload = MatchCreateDto(
        opponent="Example FC",
        date=date(2026, 6, 22),
        start_time=time(18, 0),
        end_time=time(20, 0),
        latitude=33.5731,
        longitude=-7.5898,
        manager_id=None,
    )
    session = SimpleNamespace(commit=AsyncMock())
    created_match = SimpleNamespace(id=13)
    refreshed_match = SimpleNamespace(id=13)
    players = [SimpleNamespace(id=5), SimpleNamespace(id=9)]

    create_match = AsyncMock(return_value=created_match)
    list_players = AsyncMock(return_value=players)
    replace_players = AsyncMock()
    require_match = AsyncMock(return_value=refreshed_match)
    monkeypatch.setattr("app.services.matches.matches_service.matches_repo.create", create_match)
    monkeypatch.setattr(
        "app.services.matches.matches_service.users_repo.list_by_role_name", list_players
    )
    monkeypatch.setattr(
        "app.services.matches.matches_service.matches_repo.replace_players", replace_players
    )
    monkeypatch.setattr(
        "app.services.matches.matches_service.matches_repo.require_by_id", require_match
    )
    monkeypatch.setattr(
        "app.services.matches.matches_service.matches_mapper.to_response",
        lambda current_match: match_response(current_match.id),
    )

    result = await matches_service.create_match(session, payload)

    assert result.id == created_match.id
    create_match.assert_awaited_once()
    list_players.assert_awaited_once_with(session, RoleName.PLAYER.value)
    replace_players.assert_awaited_once_with(session, match_id=created_match.id, player_ids=[5, 9])
    session.commit.assert_awaited_once()
    require_match.assert_awaited_once_with(session, created_match.id)


def test_match_assign_players_accepts_empty_list_for_removal() -> None:
    payload = MatchAssignPlayersDto(player_ids=[])

    assert payload.player_ids == []


def played_match() -> SimpleNamespace:
    return SimpleNamespace(
        id=21,
        date=date(2000, 1, 1),
        start_time=time(18, 0),
        end_time=time(20, 0),
    )


@pytest.mark.asyncio
async def test_update_match_rejects_played_match(monkeypatch) -> None:
    session = SimpleNamespace(commit=AsyncMock())
    get_match = AsyncMock(return_value=played_match())
    monkeypatch.setattr("app.services.matches.matches_service.matches_repo.get_by_id", get_match)

    with pytest.raises(HTTPException, match="Played matches cannot be edited or deleted"):
        await matches_service.update_match(
            session,
            21,
            MatchUpdateDto(opponent="Updated FC"),
        )

    session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_delete_match_rejects_played_match(monkeypatch) -> None:
    session = SimpleNamespace(commit=AsyncMock())
    get_match = AsyncMock(return_value=played_match())
    delete_match = AsyncMock()
    monkeypatch.setattr("app.services.matches.matches_service.matches_repo.get_by_id", get_match)
    monkeypatch.setattr(
        "app.services.matches.matches_service.matches_repo.soft_delete", delete_match
    )

    with pytest.raises(HTTPException, match="Played matches cannot be edited or deleted"):
        await matches_service.delete_match(session, 21, SimpleNamespace(id=1))

    delete_match.assert_not_awaited()
    session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_assign_players_rejects_played_match(monkeypatch) -> None:
    session = SimpleNamespace(commit=AsyncMock())
    get_match = AsyncMock(return_value=played_match())
    replace_players = AsyncMock()
    monkeypatch.setattr("app.services.matches.matches_service.matches_repo.get_by_id", get_match)
    monkeypatch.setattr(
        "app.services.matches.matches_service.matches_repo.replace_players", replace_players
    )

    with pytest.raises(HTTPException, match="Played matches cannot be edited or deleted"):
        await matches_service.assign_players(
            session,
            21,
            MatchAssignPlayersDto(player_ids=[]),
            SimpleNamespace(id=1),
        )

    replace_players.assert_not_awaited()
    session.commit.assert_not_awaited()
