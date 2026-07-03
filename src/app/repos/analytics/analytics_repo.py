from dataclasses import dataclass
from datetime import date

from app.common.enums import AttendanceStatus, ReviewStatus, RoleName
from app.models.attendance.attendance_records import AttendanceRecord
from app.models.auth.roles import Role
from app.models.auth.users import User
from app.models.matches.match_players import MatchPlayer
from app.models.matches.matches import Match
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


@dataclass(frozen=True)
class PendingReviewCounts:
    total: int
    urgent: int


class AnalyticsRepo:
    async def list_period_matches(
        self,
        session: AsyncSession,
        *,
        date_from: date,
        date_to: date,
    ) -> list[Match]:
        result = await session.execute(
            self._dashboard_match_select().where(
                Match.deleted_at.is_(None),
                Match.date >= date_from,
                Match.date <= date_to,
            )
        )
        return list(result.scalars().unique().all())

    async def list_operational_matches(
        self,
        session: AsyncSession,
        *,
        date_from: date,
    ) -> list[Match]:
        result = await session.execute(
            self._dashboard_match_select()
            .where(
                Match.deleted_at.is_(None),
                Match.date >= date_from,
            )
            .order_by(Match.date.asc(), Match.start_time.asc())
        )
        return list(result.scalars().unique().all())

    async def get_pending_review_counts(
        self,
        session: AsyncSession,
    ) -> PendingReviewCounts:
        urgent_condition = AttendanceRecord.validation_status.in_(
            [AttendanceStatus.SUSPICIOUS, AttendanceStatus.REJECTED]
        )
        row = (
            await session.execute(
                select(
                    func.count(AttendanceRecord.id),
                    func.sum(case((urgent_condition, 1), else_=0)),
                )
                .join(AttendanceRecord.match)
                .where(
                    Match.deleted_at.is_(None),
                    AttendanceRecord.voided_at.is_(None),
                    AttendanceRecord.review_status == ReviewStatus.PENDING,
                )
            )
        ).one()
        return PendingReviewCounts(total=int(row[0] or 0), urgent=int(row[1] or 0))

    async def list_review_queue(
        self,
        session: AsyncSession,
        *,
        limit: int,
    ) -> list[AttendanceRecord]:
        priority = case(
            (AttendanceRecord.validation_status == AttendanceStatus.REJECTED, 0),
            (AttendanceRecord.validation_status == AttendanceStatus.SUSPICIOUS, 1),
            else_=2,
        )
        result = await session.execute(
            select(AttendanceRecord)
            .join(AttendanceRecord.match)
            .options(
                selectinload(AttendanceRecord.match),
                selectinload(AttendanceRecord.player).selectinload(User.role),
            )
            .where(
                Match.deleted_at.is_(None),
                AttendanceRecord.voided_at.is_(None),
                AttendanceRecord.review_status == ReviewStatus.PENDING,
            )
            .order_by(priority.asc(), AttendanceRecord.timestamp.asc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_active_users_by_role(
        self,
        session: AsyncSession,
    ) -> dict[str, int]:
        result = await session.execute(
            select(Role.name, func.count(User.id))
            .join(User, User.role_id == Role.id)
            .where(
                User.deleted_at.is_(None),
                User.is_active.is_(True),
                Role.name.in_([RoleName.PLAYER.value, RoleName.MANAGER.value]),
            )
            .group_by(Role.name)
        )
        return {str(role_name): int(count) for role_name, count in result.all()}

    def _dashboard_match_select(self):
        return select(Match).options(
            selectinload(Match.manager).selectinload(User.role),
            selectinload(Match.players)
            .selectinload(MatchPlayer.player)
            .selectinload(User.role),
            selectinload(Match.attendance_records)
            .selectinload(AttendanceRecord.player)
            .selectinload(User.role),
        )


analytics_repo = AnalyticsRepo()
