from datetime import datetime
from types import SimpleNamespace

import app.models  # noqa: F401
from app.common.enums import ReviewStatus, RoleName
from app.common.time import MATCH_TIMEZONE
from app.core.database import Base
from app.mappers.attendance.attendance_mapper import attendance_mapper
from app.models.attendance.attendance_records import AttendanceRecord
from app.models.auth.users import User
from app.models.matches.matches import Match
from app.models.media.media import Media
from app.repos.attendance.attendance_repo import attendance_repo
from app.seeders.attendance_seed import seed_attendance
from app.seeders.auth_seed import seed_auth
from app.seeders.manager_seed import seed_managers
from app.seeders.match_seed import seed_matches, seeded_day_offsets
from app.seeders.player_seed import seed_players
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


async def test_seeders_match_current_schema_and_cover_rolling_dates(tmp_path, monkeypatch) -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    monkeypatch.setattr(
        "app.seeders.attendance_seed.get_settings",
        lambda: SimpleNamespace(upload_dir=tmp_path),
    )

    async with session_factory() as session:
        roles, admin = await seed_auth(session)
        managers = await seed_managers(session, roles, admin)
        players = await seed_players(session, roles, admin)
        matches = await seed_matches(session, managers, players, admin)
        await seed_attendance(session, matches, admin)
        await session.commit()

        today = datetime.now(MATCH_TIMEZONE).date()
        match_dates = set((await session.scalars(select(Match.date))).all())
        expected_dates = {today.fromordinal(today.toordinal() + offset) for offset in range(-7, 8)}
        assert expected_dates <= match_dates
        assert seeded_day_offsets() == set(range(-7, 8))
        assert RoleName.SUB_ADMIN.value in roles

        seeded_users = (
            await session.scalars(
                select(User).where(
                    User.role_id.in_(
                        [roles[RoleName.MANAGER.value].id, roles[RoleName.PLAYER.value].id]
                    )
                )
            )
        ).all()
        assert seeded_users
        assert all(
            user.phone_number and user.phone_number.startswith("+212") for user in seeded_users
        )
        assert all(user.address for user in seeded_users)
        assert all(user.created_by_user_id == admin.id for user in seeded_users)
        assert all(match.created_by_user_id == admin.id for match in matches)

        review_statuses = set((await session.scalars(select(AttendanceRecord.review_status))).all())
        assert review_statuses == {
            ReviewStatus.PENDING,
            ReviewStatus.APPROVED,
            ReviewStatus.REJECTED,
        }

        attendance_count = await session.scalar(select(func.count(AttendanceRecord.id)))
        media_count = await session.scalar(select(func.count(Media.id)))
        voided_count = await session.scalar(
            select(func.count(AttendanceRecord.id)).where(AttendanceRecord.voided_at.is_not(None))
        )
        assert attendance_count
        assert media_count == attendance_count
        assert voided_count == 1

        attendance_records = await attendance_repo.list_all(session)
        mapped_attendance = attendance_mapper.to_response(attendance_records[0])
        assert mapped_attendance.match_opponent

    await engine.dispose()
