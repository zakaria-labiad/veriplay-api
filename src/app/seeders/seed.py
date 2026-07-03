import asyncio

from app.core.database import async_session_factory
from app.seeders.attendance_seed import seed_attendance
from app.seeders.auth_seed import seed_auth
from app.seeders.manager_seed import seed_managers
from app.seeders.match_seed import seed_matches
from app.seeders.player_seed import seed_players


async def seed() -> None:
    async with async_session_factory() as session:
        roles, admin = await seed_auth(session)
        managers = await seed_managers(session, roles, admin)
        players = await seed_players(session, roles, admin)
        matches = await seed_matches(session, managers, players, admin)
        await seed_attendance(session, matches, admin)
        await session.commit()


if __name__ == "__main__":
    asyncio.run(seed())
