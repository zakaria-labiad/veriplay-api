from dataclasses import dataclass
from datetime import datetime, time, timedelta

from app.common.time import MATCH_TIMEZONE
from app.models.auth.users import User
from app.models.matches.matches import Match
from app.repos.matches.matches_repo import matches_repo
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class MoroccanFixture:
    day_offset: int
    opponent: str
    latitude: float
    longitude: float
    radius_meters: int


MOROCCAN_FIXTURES = [
    MoroccanFixture(-7, "Raja Club Athletic", 33.5829, -7.6467, 140),
    MoroccanFixture(-6, "Wydad Athletic Club", 33.5753, -7.5615, 140),
    MoroccanFixture(-5, "AS FAR", 34.2566, -6.5849, 130),
    MoroccanFixture(-4, "FUS Rabat", 33.9844, -6.8246, 120),
    MoroccanFixture(-3, "Renaissance Sportive de Berkane", 34.9226, -2.3192, 115),
    MoroccanFixture(-2, "Ittihad Tanger", 35.7411, -5.8581, 130),
    MoroccanFixture(-1, "Moghreb Athletic Tétouan", 35.5786, -5.3543, 115),
    MoroccanFixture(0, "Hassania Union Sport Agadir", 30.4272, -9.5409, 125),
    MoroccanFixture(0, "Olympique de Safi", 32.2947, -9.2311, 115),
    MoroccanFixture(0, "Maghreb Association Sportive de Fès", 34.0026, -4.9688, 120),
    MoroccanFixture(1, "COD Meknès", 33.8930, -5.5670, 110),
    MoroccanFixture(2, "Difaâ Hassani El Jadidi", 33.2352, -8.5119, 125),
    MoroccanFixture(3, "Olympique Club de Khouribga", 32.8884, -6.9064, 115),
    MoroccanFixture(4, "Chabab Mohammédia", 33.6968, -7.3874, 110),
    MoroccanFixture(5, "Union Touarga", 33.9844, -6.8246, 110),
    MoroccanFixture(6, "Mouloudia Club d'Oujda", 34.6681, -1.9262, 120),
    MoroccanFixture(7, "Kawkab Athletic Club de Marrakech", 31.7069, -7.9806, 130),
]


def seeded_day_offsets() -> set[int]:
    return {fixture.day_offset for fixture in MOROCCAN_FIXTURES}


def _minutes_as_time(total_minutes: int) -> time:
    bounded_minutes = max(0, min(total_minutes, 23 * 60 + 59))
    return time(bounded_minutes // 60, bounded_minutes % 60)


def _today_match_times(slot: int, now: datetime) -> tuple[time, time]:
    current_minutes = now.hour * 60 + now.minute
    if slot == 0:
        end_minutes = max(1, current_minutes - 60)
        start_minutes = max(0, end_minutes - 120)
    elif slot == 1:
        start_minutes = max(0, current_minutes - 45)
        end_minutes = min(23 * 60 + 59, current_minutes + 45)
    else:
        start_minutes = min(23 * 60 + 58, current_minutes + 60)
        end_minutes = min(23 * 60 + 59, start_minutes + 120)

    if start_minutes >= end_minutes:
        start_minutes = max(0, end_minutes - 1)
    return _minutes_as_time(start_minutes), _minutes_as_time(end_minutes)


def _match_times(index: int, fixture: MoroccanFixture, now: datetime) -> tuple[time, time]:
    if fixture.day_offset == 0:
        today_slot = sum(
            1 for earlier_fixture in MOROCCAN_FIXTURES[:index] if earlier_fixture.day_offset == 0
        )
        return _today_match_times(today_slot, now)

    hour = [15, 16, 17, 18, 19, 20][index % 6]
    return time(hour, 0), time(hour + 2, 0)


async def seed_matches(
    session: AsyncSession,
    managers: list[User],
    players: list[User],
    created_by: User | None = None,
) -> list[Match]:
    now = datetime.now(MATCH_TIMEZONE)
    today = now.date()
    active_managers = [manager for manager in managers if manager.is_active] or managers
    active_players = [player for player in players if player.is_active] or players
    seeded_matches: list[Match] = []

    for index, fixture in enumerate(MOROCCAN_FIXTURES):
        match_day = today + timedelta(days=fixture.day_offset)
        start_time, end_time = _match_times(index, fixture, now)
        manager = active_managers[index % len(active_managers)]
        match = await _get_seed_match(session, fixture.opponent)

        if match is None:
            match = Match(
                opponent=fixture.opponent,
                date=match_day,
                start_time=start_time,
                end_time=end_time,
                latitude=fixture.latitude,
                longitude=fixture.longitude,
                zone_radius_meters=fixture.radius_meters,
                attendance_buffer_minutes=10,
                manager_id=manager.id,
                created_by_user_id=created_by.id if created_by else None,
            )
            match = await matches_repo.create(session, match)
        else:
            match.date = match_day
            match.start_time = start_time
            match.end_time = end_time
            match.latitude = fixture.latitude
            match.longitude = fixture.longitude
            match.zone_radius_meters = fixture.radius_meters
            match.attendance_buffer_minutes = 10
            match.manager_id = manager.id
            match.created_by_user_id = created_by.id if created_by else None
            match.deleted_at = None
            match.deleted_by_user_id = None
            match.delete_reason = None
            await session.flush()

        player_count = 10 + (index % 9)
        start_index = (index * 3) % len(active_players)
        assigned_players = [
            active_players[(start_index + offset) % len(active_players)].id
            for offset in range(player_count)
        ]
        await matches_repo.replace_players(session, match_id=match.id, player_ids=assigned_players)
        session.expire(match, ["players"])
        seeded_matches.append(await matches_repo.require_by_id(session, match.id))

    return seeded_matches


async def _get_seed_match(session: AsyncSession, opponent: str) -> Match | None:
    result = await session.execute(
        select(Match).where(Match.opponent == opponent).order_by(Match.id).limit(1)
    )
    return result.scalar_one_or_none()
