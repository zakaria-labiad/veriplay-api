from datetime import date

from app.common.enums import MatchStatus, RoleName
from app.common.time import combine_match_datetime, match_status_for
from app.core.qr_tokens import register_qr_token, revoke_qr_token
from app.core.security import create_qr_token
from app.exceptions.http_exceptions import bad_request, forbidden, not_found
from app.mappers.attendance.attendance_mapper import attendance_mapper
from app.mappers.matches.matches_mapper import matches_mapper
from app.models.auth.users import User
from app.models.matches.matches import Match
from app.repos.matches.matches_repo import matches_repo
from app.repos.users.users_repo import users_repo
from app.schemas.matches.matches_dto import (
    MatchAssignPlayersDto,
    MatchCreateDto,
    MatchResponseDto,
    MatchUpdateDto,
    PlayerMatchResponseDto,
    QrGenerateRequestDto,
    QrGenerateResponseDto,
    QrRevokeRequestDto,
)
from app.services.media.media_service import media_service
from app.validators.matches.matches_validator import matches_validator
from sqlalchemy.ext.asyncio import AsyncSession

MatchSortField = str | None
SortDirection = str | None


class MatchService:
    async def list_matches(
        self,
        session: AsyncSession,
        *,
        search: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        manager_id: int | None = None,
        created_by_user_id: int | None = None,
        min_players: int | None = None,
        max_players: int | None = None,
        sort_by: MatchSortField = None,
        sort_dir: SortDirection = None,
    ) -> list[MatchResponseDto]:
        matches = await matches_repo.list_all(
            session,
            search=search,
            date_from=date_from,
            date_to=date_to,
            manager_id=manager_id,
            created_by_user_id=created_by_user_id,
        )
        matches = self._query_matches(
            matches,
            min_players=min_players,
            max_players=max_players,
            sort_by=sort_by,
            sort_dir=sort_dir,
        )
        return [matches_mapper.to_response(match) for match in matches]

    async def list_today_for_manager(
        self,
        session: AsyncSession,
        manager: User,
        *,
        search: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        min_players: int | None = None,
        max_players: int | None = None,
        sort_by: MatchSortField = None,
        sort_dir: SortDirection = None,
    ) -> list[MatchResponseDto]:
        matches = await matches_repo.list_today_for_manager(
            session,
            manager.id,
            search=search,
            date_from=date_from,
            date_to=date_to,
        )
        matches = self._query_matches(
            matches,
            min_players=min_players,
            max_players=max_players,
            sort_by=sort_by,
            sort_dir=sort_dir,
        )
        return [matches_mapper.to_response(match) for match in matches]

    async def list_today_for_player(
        self,
        session: AsyncSession,
        player: User,
        *,
        search: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        min_players: int | None = None,
        max_players: int | None = None,
        sort_by: MatchSortField = None,
        sort_dir: SortDirection = None,
    ) -> list[MatchResponseDto]:
        matches = await matches_repo.list_today_for_player(
            session,
            player.id,
            search=search,
            date_from=date_from,
            date_to=date_to,
        )
        matches = self._query_matches(
            matches,
            min_players=min_players,
            max_players=max_players,
            sort_by=sort_by,
            sort_dir=sort_dir,
        )
        return [matches_mapper.to_response(match) for match in matches]

    async def get_match(self, session: AsyncSession, match_id: int) -> MatchResponseDto:
        match = await matches_repo.get_by_id(session, match_id)
        if match is None:
            raise not_found("Match not found")
        return matches_mapper.to_response(match)

    async def list_for_player(
        self, session: AsyncSession, player_id: int
    ) -> list[PlayerMatchResponseDto]:
        player = await users_repo.get_by_id(session, player_id)
        if player is None or player.role.name != RoleName.PLAYER.value:
            raise not_found("Player not found")

        matches = await matches_repo.list_for_player(session, player_id)
        attendance_ids = [
            record.id
            for match in matches
            for record in match.attendance_records
            if record.player_id == player_id and record.voided_at is None
        ]
        media_by_record_id = await media_service.list_attendance_photos(
            session, attendance_ids
        )
        return [
            PlayerMatchResponseDto(
                match=matches_mapper.to_response(match),
                attendance=attendance_mapper.to_player_attendance(
                    [
                        record
                        for record in match.attendance_records
                        if record.player_id == player_id and record.voided_at is None
                    ],
                    media_by_record_id,
                ),
            )
            for match in matches
        ]

    async def create_match(
        self,
        session: AsyncSession,
        payload: MatchCreateDto,
        created_by: User | None = None,
    ) -> MatchResponseDto:
        matches_validator.validate_time_order(
            combine_match_datetime(payload.date, payload.start_time),
            combine_match_datetime(payload.date, payload.end_time),
        )
        await self._validate_manager(session, payload.manager_id)
        match = Match(
            opponent=payload.opponent,
            date=payload.date,
            start_time=payload.start_time,
            end_time=payload.end_time,
            latitude=payload.latitude,
            longitude=payload.longitude,
            manager_id=payload.manager_id,
            created_by_user_id=created_by.id if created_by else None,
        )
        created = await matches_repo.create(session, match)
        players = await users_repo.list_by_role_name(session, RoleName.PLAYER.value)
        await matches_repo.replace_players(
            session,
            match_id=created.id,
            player_ids=[player.id for player in players],
        )
        await session.commit()
        refreshed = await matches_repo.require_by_id(session, created.id)
        return matches_mapper.to_response(refreshed)

    async def update_match(
        self, session: AsyncSession, match_id: int, payload: MatchUpdateDto
    ) -> MatchResponseDto:
        match = await matches_repo.get_by_id(session, match_id)
        if match is None:
            raise not_found("Match not found")
        self._ensure_match_editable(match)
        await self._validate_manager(session, payload.manager_id)
        provided_fields = payload.model_fields_set
        for field_name in (
            "opponent",
            "date",
            "start_time",
            "end_time",
            "latitude",
            "longitude",
            "manager_id",
        ):
            value = getattr(payload, field_name)
            if field_name in provided_fields and (value is not None or field_name == "manager_id"):
                setattr(match, field_name, value)
        matches_validator.validate_time_order(
            combine_match_datetime(match.date, match.start_time),
            combine_match_datetime(match.date, match.end_time),
        )
        await session.commit()
        refreshed = await matches_repo.require_by_id(session, match_id)
        return matches_mapper.to_response(refreshed)

    async def delete_match(
        self, session: AsyncSession, match_id: int, deleted_by: User
    ) -> None:
        match = await matches_repo.get_by_id(session, match_id)
        if match is None:
            raise not_found("Match not found")
        self._ensure_match_editable(match)
        await matches_repo.soft_delete(
            session,
            match,
            deleted_by_user_id=deleted_by.id,
        )
        await session.commit()

    async def restore_match(self, session: AsyncSession, match_id: int) -> MatchResponseDto:
        match = await matches_repo.get_by_id(session, match_id, include_deleted=True)
        if match is None or match.deleted_at is None:
            raise not_found("Deleted match not found")
        match.deleted_at = None
        match.deleted_by_user_id = None
        match.delete_reason = None
        await session.commit()
        return matches_mapper.to_response(match)

    async def assign_players(
        self,
        session: AsyncSession,
        match_id: int,
        payload: MatchAssignPlayersDto,
        changed_by: User,
    ) -> MatchResponseDto:
        match = await matches_repo.get_by_id(session, match_id)
        if match is None:
            raise not_found("Match not found")
        self._ensure_match_editable(match)
        for player_id in payload.player_ids:
            player = await users_repo.get_by_id(session, player_id)
            if player is None or player.role.name != RoleName.PLAYER.value:
                raise bad_request("Only Player users can be assigned to a match")
        await matches_repo.replace_players(
            session,
            match_id=match_id,
            player_ids=payload.player_ids,
            changed_by_user_id=changed_by.id,
        )
        await session.commit()
        refreshed = await matches_repo.require_by_id(session, match_id)
        return matches_mapper.to_response(refreshed)

    async def generate_qr(
        self,
        session: AsyncSession,
        match_id: int,
        manager: User,
        payload: QrGenerateRequestDto,
    ) -> QrGenerateResponseDto:
        match = await matches_repo.get_by_id(session, match_id)
        if match is None:
            raise not_found("Match not found")
        if match.manager_id != manager.id:
            raise forbidden("Only the assigned manager can generate QR codes for this match")
        token, expires_at = create_qr_token(match.id, manager.id, payload.checkpoint)
        register_qr_token(
            token,
            match_id=match.id,
            manager_id=manager.id,
            checkpoint=payload.checkpoint,
            expires_at=expires_at,
        )
        return QrGenerateResponseDto(
            qr_token=token,
            checkpoint=payload.checkpoint,
            expires_at=expires_at,
        )

    async def revoke_qr(
        self,
        session: AsyncSession,
        match_id: int,
        manager: User,
        payload: QrRevokeRequestDto,
    ) -> None:
        match = await matches_repo.get_by_id(session, match_id)
        if match is None:
            raise not_found("Match not found")
        if match.manager_id != manager.id:
            raise forbidden("Only the assigned manager can revoke QR codes for this match")
        revoke_qr_token(payload.qr_token)

    async def _validate_manager(self, session: AsyncSession, manager_id: int | None) -> None:
        if manager_id is None:
            return
        manager = await users_repo.get_by_id(session, manager_id)
        if manager is None or manager.role.name != RoleName.MANAGER.value:
            raise bad_request("Assigned manager must have the Manager role")

    def _ensure_match_editable(self, match: Match) -> None:
        if match_status_for(match.date, match.start_time, match.end_time) == MatchStatus.PLAYED:
            raise bad_request("Played matches cannot be edited or deleted")

    def _query_matches(
        self,
        matches: list[Match],
        *,
        min_players: int | None,
        max_players: int | None,
        sort_by: MatchSortField,
        sort_dir: SortDirection,
    ) -> list[Match]:
        if min_players is not None:
            matches = [
                match for match in matches if self._active_player_count(match) >= min_players
            ]
        if max_players is not None:
            matches = [
                match for match in matches if self._active_player_count(match) <= max_players
            ]
        sorters = {
            "opponent": lambda match: match.opponent.lower(),
            "status": lambda match: {
                "Not yet": 0,
                "In progress": 1,
                "Played": 2,
            }[match_status_for(match.date, match.start_time, match.end_time).value],
            "date": lambda match: match.date,
            "manager": lambda match: match.manager.full_name.lower() if match.manager else "",
            "players": self._active_player_count,
        }
        if sort_by in sorters and sort_dir in {"asc", "desc"}:
            matches = sorted(matches, key=sorters[sort_by], reverse=sort_dir == "desc")
        return matches

    def _active_player_count(self, match: Match) -> int:
        return sum(
            assignment.removed_at is None and assignment.player.deleted_at is None
            for assignment in match.players
        )


matches_service = MatchService()
