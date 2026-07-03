from datetime import UTC, date, datetime

from app.models.attendance.attendance_records import AttendanceRecord
from app.models.auth.users import User
from app.models.matches.match_players import MatchPlayer
from app.models.matches.matches import Match
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


class MatchRepo:
    async def list_all(
        self,
        session: AsyncSession,
        *,
        search: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        manager_id: int | None = None,
        created_by_user_id: int | None = None,
    ) -> list[Match]:
        result = await session.execute(
            self._apply_filters(
                self._base_select(),
                search=search,
                date_from=date_from,
                date_to=date_to,
                manager_id=manager_id,
                created_by_user_id=created_by_user_id,
            ).order_by(Match.date.desc())
        )
        return list(result.scalars().unique().all())

    async def list_today_for_manager(
        self,
        session: AsyncSession,
        manager_id: int,
        *,
        search: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Match]:
        today = datetime.now(UTC).date()
        result = await session.execute(
            self._apply_filters(
                self._base_select().where(Match.manager_id == manager_id),
                search=search,
                date_from=date_from or today,
                date_to=date_to or today,
            ).order_by(Match.date.asc(), Match.start_time.asc())
        )
        return list(result.scalars().unique().all())

    async def list_today_for_player(
        self,
        session: AsyncSession,
        player_id: int,
        *,
        search: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Match]:
        today = datetime.now(UTC).date()
        result = await session.execute(
            self._apply_filters(
                self._base_select()
                .join(Match.players)
                .where(
                    MatchPlayer.player_id == player_id,
                    MatchPlayer.removed_at.is_(None),
                ),
                search=search,
                date_from=date_from or today,
                date_to=date_to or today,
            ).order_by(Match.date.asc(), Match.start_time.asc())
        )
        return list(result.scalars().unique().all())

    async def list_for_player(self, session: AsyncSession, player_id: int) -> list[Match]:
        result = await session.execute(
            self._base_select()
            .join(Match.players)
            .where(
                MatchPlayer.player_id == player_id,
                MatchPlayer.removed_at.is_(None),
            )
            .order_by(Match.date.desc(), Match.start_time.desc())
        )
        return list(result.scalars().unique().all())

    async def get_by_id(
        self, session: AsyncSession, match_id: int, *, include_deleted: bool = False
    ) -> Match | None:
        query = self._base_select(include_deleted=include_deleted).where(Match.id == match_id)
        result = await session.execute(query)
        return result.scalars().unique().one_or_none()

    async def create(self, session: AsyncSession, match: Match) -> Match:
        session.add(match)
        await session.flush()
        return await self.require_by_id(session, match.id)

    async def soft_delete(
        self,
        session: AsyncSession,
        match: Match,
        *,
        deleted_by_user_id: int,
        reason: str | None = None,
    ) -> None:
        match.deleted_at = datetime.now(UTC)
        match.deleted_by_user_id = deleted_by_user_id
        match.delete_reason = reason
        await session.flush()

    async def require_by_id(self, session: AsyncSession, match_id: int) -> Match:
        match = await self.get_by_id(session, match_id)
        if match is None:
            raise LookupError("Match not found")
        return match

    async def replace_players(
        self,
        session: AsyncSession,
        *,
        match_id: int,
        player_ids: list[int],
        changed_by_user_id: int | None = None,
    ) -> None:
        await self.require_by_id(session, match_id)
        result = await session.execute(
            select(MatchPlayer).where(MatchPlayer.match_id == match_id)
        )
        existing = {assignment.player_id: assignment for assignment in result.scalars().all()}
        desired = set(player_ids)
        changed_at = datetime.now(UTC)

        for player_id, assignment in existing.items():
            if player_id in desired:
                assignment.removed_at = None
                assignment.removed_by_user_id = None
            elif assignment.removed_at is None:
                assignment.removed_at = changed_at
                assignment.removed_by_user_id = changed_by_user_id

        for player_id in sorted(desired - existing.keys()):
            session.add(MatchPlayer(match_id=match_id, player_id=player_id))
        await session.flush()

    async def player_belongs_to_match(
        self, session: AsyncSession, *, match_id: int, player_id: int
    ) -> bool:
        result = await session.execute(
            select(MatchPlayer).where(
                MatchPlayer.match_id == match_id,
                MatchPlayer.player_id == player_id,
                MatchPlayer.removed_at.is_(None),
            )
        )
        return result.scalar_one_or_none() is not None

    def _base_select(self, *, include_deleted: bool = False):
        query = select(Match).options(
            selectinload(Match.manager).selectinload(User.role),
            selectinload(Match.players).selectinload(MatchPlayer.player).selectinload(User.role),
            selectinload(Match.attendance_records)
            .selectinload(AttendanceRecord.player)
            .selectinload(User.role),
        )
        if not include_deleted:
            query = query.where(Match.deleted_at.is_(None))
        return query

    def _apply_filters(
        self,
        query,
        *,
        search: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        manager_id: int | None = None,
        created_by_user_id: int | None = None,
    ):
        if search:
            term = f"%{search.strip()}%"
            query = query.where(
                or_(Match.opponent.ilike(term), Match.manager.has(User.full_name.ilike(term)))
            )
        if date_from is not None:
            query = query.where(Match.date >= date_from)
        if date_to is not None:
            query = query.where(Match.date <= date_to)
        if manager_id is not None:
            query = query.where(Match.manager_id == manager_id)
        if created_by_user_id is not None:
            query = query.where(Match.created_by_user_id == created_by_user_id)
        return query


matches_repo = MatchRepo()
