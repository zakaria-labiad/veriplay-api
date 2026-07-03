from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import app.models  # noqa: F401
import pytest
from app.api.dependencies import get_current_user
from app.common.enums import AttendanceStatus, MatchStatus, RoleName
from app.common.time import MATCH_TIMEZONE, combine_match_datetime, match_status_for
from app.core.database import Base, get_session
from app.main import create_app
from app.schemas.analytics.analytics_dto import AnalyticsDateRangeDto
from app.seeders.attendance_seed import seed_attendance
from app.seeders.auth_seed import seed_auth
from app.seeders.manager_seed import seed_managers
from app.seeders.match_seed import seed_matches
from app.seeders.player_seed import seed_players
from app.services.analytics.analytics_service import analytics_service
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


@pytest.fixture
async def analytics_session(tmp_path, monkeypatch):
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
        managers = await seed_managers(session, roles)
        players = await seed_players(session, roles)
        matches = await seed_matches(session, managers, players)
        await seed_attendance(session, matches, admin)
        await session.commit()
        yield session, roles, admin, managers, matches

    await engine.dispose()


def test_analytics_date_range_rejects_inverted_dates() -> None:
    today = datetime.now(MATCH_TIMEZONE).date()

    with pytest.raises(ValidationError, match="date_from must be before"):
        AnalyticsDateRangeDto(
            date_from=today,
            date_to=today - timedelta(days=1),
        )


async def test_empty_dashboard_uses_zero_safe_metrics() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    today = datetime.now(MATCH_TIMEZONE).date()
    async with session_factory() as session:
        dashboard = await analytics_service.get_admin_dashboard(
            session,
            AnalyticsDateRangeDto(date_from=today, date_to=today),
        )

    assert dashboard.summary.attendance_completion_rate == 0
    assert dashboard.summary.evidence_concern_rate == 0
    assert dashboard.checkpoint_completion
    assert all(item.expected == 0 for item in dashboard.checkpoint_completion)
    assert dashboard.review_queue == []
    assert dashboard.players_needing_attention == []
    await engine.dispose()


async def test_dashboard_calculates_metrics_and_prioritizes_review_work(
    analytics_session,
) -> None:
    session, _, _, _, matches = analytics_session
    now = datetime.now(UTC)
    today = now.astimezone(MATCH_TIMEZONE).date()
    played_match = next(
        match
        for match in matches
        if match_status_for(match.date, match.start_time, match.end_time, now)
        == MatchStatus.PLAYED
    )
    removed_assignment = played_match.players[0]
    removed_assignment.removed_at = combine_match_datetime(
        played_match.date,
        played_match.end_time,
    ) - timedelta(minutes=1)

    upcoming_match = next(
        match
        for match in matches
        if match_status_for(match.date, match.start_time, match.end_time, now)
        == MatchStatus.NOT_YET
    )
    upcoming_match.manager_id = None
    for assignment in upcoming_match.players:
        assignment.removed_at = now
    await session.commit()
    session.expire_all()

    dashboard = await analytics_service.get_admin_dashboard(
        session,
        AnalyticsDateRangeDto(
            date_from=today - timedelta(days=7),
            date_to=today + timedelta(days=7),
        ),
        now=now,
    )

    completion = next(
        item for item in dashboard.match_completion if item.match_id == played_match.id
    )
    assert completion.assigned_players == len(played_match.players) - 1
    assert dashboard.summary.expected_checkpoints == sum(
        item.expected for item in dashboard.checkpoint_completion
    )
    assert dashboard.summary.submitted_checkpoints == sum(
        item.completed for item in dashboard.checkpoint_completion
    )
    assert sum(item.count for item in dashboard.review_breakdown) == sum(
        item.valid + item.suspicious + item.rejected
        for item in dashboard.validation_trend
    )
    priorities = {
        AttendanceStatus.REJECTED: 0,
        AttendanceStatus.SUSPICIOUS: 1,
        AttendanceStatus.VALID: 2,
    }
    queue_priorities = [
        priorities[item.validation_status] for item in dashboard.review_queue
    ]
    assert queue_priorities == sorted(queue_priorities)
    assert dashboard.players_needing_attention == sorted(
        dashboard.players_needing_attention,
        key=lambda item: (
            item.completion_rate,
            -item.evidence_concerns,
            item.player_name.lower(),
        ),
    )
    readiness = next(
        item for item in dashboard.upcoming_matches if item.match_id == upcoming_match.id
    )
    assert readiness.readiness_issues == ["missing_manager", "no_active_players"]
    assert dashboard.summary.matches_needing_setup >= 1


async def test_admin_dashboard_route_allows_administrators_only(analytics_session) -> None:
    session, _, admin, managers, _ = analytics_session
    app = create_app()

    async def override_session():
        yield session

    async def override_admin():
        return admin

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_user] = override_admin
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v0/analytics/admin-dashboard")
    assert response.status_code == 200

    async def override_sub_admin():
        return SimpleNamespace(role=SimpleNamespace(name=RoleName.SUB_ADMIN.value))

    app.dependency_overrides[get_current_user] = override_sub_admin
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        sub_admin_response = await client.get("/api/v0/analytics/admin-dashboard")
    assert sub_admin_response.status_code == 200

    async def override_manager():
        return managers[0]

    app.dependency_overrides[get_current_user] = override_manager
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        forbidden_response = await client.get("/api/v0/analytics/admin-dashboard")
        invalid_range_response = await client.get(
            "/api/v0/analytics/admin-dashboard",
            params={"date_from": "2026-07-02", "date_to": "2026-07-01"},
        )

    assert forbidden_response.status_code == 403
    assert invalid_range_response.status_code == 422
