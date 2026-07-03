from datetime import date
from typing import Annotated

from app.api.dependencies import require_roles
from app.common.enums import RoleName
from app.core.database import get_session
from app.models.auth.users import User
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
from app.services.matches.matches_service import matches_service
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/matches", tags=["matches"])

Administrative = Depends(require_roles(RoleName.ADMIN, RoleName.SUB_ADMIN))
ManagerOnly = Depends(require_roles(RoleName.MANAGER))
PlayerOnly = Depends(require_roles(RoleName.PLAYER))
AnyRole = Depends(
    require_roles(
        RoleName.ADMIN,
        RoleName.SUB_ADMIN,
        RoleName.MANAGER,
        RoleName.PLAYER,
    )
)


@router.get("", response_model=list[MatchResponseDto])
async def list_matches(
    _: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
    search: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    manager_id: int | None = None,
    created_by_user_id: int | None = None,
    min_players: int | None = None,
    max_players: int | None = None,
    sort_by: str | None = Query(default=None),
    sort_dir: str | None = Query(default=None),
) -> list[MatchResponseDto]:
    return await matches_service.list_matches(
        session,
        search=search,
        date_from=date_from,
        date_to=date_to,
        manager_id=manager_id,
        created_by_user_id=created_by_user_id,
        min_players=min_players,
        max_players=max_players,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )


@router.post("", response_model=MatchResponseDto, status_code=201)
async def create_match(
    payload: MatchCreateDto,
    administrative_user: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> MatchResponseDto:
    return await matches_service.create_match(session, payload, administrative_user)


@router.get("/manager/today", response_model=list[MatchResponseDto])
async def manager_today(
    manager: Annotated[User, ManagerOnly],
    session: Annotated[AsyncSession, Depends(get_session)],
    search: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    min_players: int | None = None,
    max_players: int | None = None,
    sort_by: str | None = Query(default=None),
    sort_dir: str | None = Query(default=None),
) -> list[MatchResponseDto]:
    return await matches_service.list_today_for_manager(
        session,
        manager,
        search=search,
        date_from=date_from,
        date_to=date_to,
        min_players=min_players,
        max_players=max_players,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )


@router.get("/player/today", response_model=list[MatchResponseDto])
async def player_today(
    player: Annotated[User, PlayerOnly],
    session: Annotated[AsyncSession, Depends(get_session)],
    search: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    min_players: int | None = None,
    max_players: int | None = None,
    sort_by: str | None = Query(default=None),
    sort_dir: str | None = Query(default=None),
) -> list[MatchResponseDto]:
    return await matches_service.list_today_for_player(
        session,
        player,
        search=search,
        date_from=date_from,
        date_to=date_to,
        min_players=min_players,
        max_players=max_players,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )


@router.get("/player/{player_id}", response_model=list[PlayerMatchResponseDto])
async def list_player_matches(
    player_id: int,
    _: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[PlayerMatchResponseDto]:
    return await matches_service.list_for_player(session, player_id)


@router.get("/{match_id}", response_model=MatchResponseDto)
async def get_match(
    match_id: int,
    _: Annotated[User, AnyRole],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> MatchResponseDto:
    return await matches_service.get_match(session, match_id)


@router.patch("/{match_id}", response_model=MatchResponseDto)
async def update_match(
    match_id: int,
    payload: MatchUpdateDto,
    _: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> MatchResponseDto:
    return await matches_service.update_match(session, match_id, payload)


@router.delete("/{match_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_match(
    match_id: int,
    admin: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await matches_service.delete_match(session, match_id, admin)


@router.post("/{match_id}/restore", response_model=MatchResponseDto)
async def restore_match(
    match_id: int,
    _: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> MatchResponseDto:
    return await matches_service.restore_match(session, match_id)


@router.put("/{match_id}/players", response_model=MatchResponseDto)
async def assign_players(
    match_id: int,
    payload: MatchAssignPlayersDto,
    admin: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> MatchResponseDto:
    return await matches_service.assign_players(session, match_id, payload, admin)


@router.post("/{match_id}/qr", response_model=QrGenerateResponseDto)
async def generate_qr(
    match_id: int,
    payload: QrGenerateRequestDto,
    manager: Annotated[User, ManagerOnly],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> QrGenerateResponseDto:
    return await matches_service.generate_qr(session, match_id, manager, payload)


@router.post("/{match_id}/qr/revoke", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_qr(
    match_id: int,
    payload: QrRevokeRequestDto,
    manager: Annotated[User, ManagerOnly],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await matches_service.revoke_qr(session, match_id, manager, payload)
