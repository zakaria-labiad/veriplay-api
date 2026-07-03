from typing import Annotated

from app.api.dependencies import require_roles
from app.common.enums import RoleName
from app.core.database import get_session
from app.models.auth.users import User
from app.schemas.attendance.attendance_dto import (
    AttendanceConfirmDto,
    AttendanceResponseDto,
    AttendanceReviewDto,
    AttendanceSummaryDto,
    AttendanceVoidDto,
)
from app.services.attendance.attendance_service import attendance_service
from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/attendance", tags=["attendance"])

Administrative = Depends(require_roles(RoleName.ADMIN, RoleName.SUB_ADMIN))
AdminOrManager = Depends(
    require_roles(RoleName.ADMIN, RoleName.SUB_ADMIN, RoleName.MANAGER)
)
PlayerOnly = Depends(require_roles(RoleName.PLAYER))


@router.get("", response_model=list[AttendanceResponseDto])
async def list_attendance(
    _: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
    reviewed_by_user_id: int | None = None,
) -> list[AttendanceResponseDto]:
    return await attendance_service.list_attendance(
        session,
        reviewed_by_user_id=reviewed_by_user_id,
    )


@router.get("/matches/{match_id}", response_model=list[AttendanceSummaryDto])
async def list_match_attendance(
    match_id: int,
    _: Annotated[User, AdminOrManager],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[AttendanceSummaryDto]:
    return await attendance_service.list_match_attendance(session, match_id)


@router.post("/confirm", response_model=AttendanceResponseDto, status_code=201)
async def confirm_attendance(
    qr_token: Annotated[str, Form(...)],
    latitude: Annotated[float, Form(...)],
    longitude: Annotated[float, Form(...)],
    photo: Annotated[UploadFile, File(...)],
    player: Annotated[User, PlayerOnly],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AttendanceResponseDto:
    payload = AttendanceConfirmDto(qr_token=qr_token, latitude=latitude, longitude=longitude)
    return await attendance_service.confirm(session, player, payload, photo)


@router.patch("/{attendance_id}/review", response_model=AttendanceResponseDto)
async def review_attendance(
    attendance_id: int,
    payload: AttendanceReviewDto,
    admin: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AttendanceResponseDto:
    return await attendance_service.review(session, attendance_id, payload, admin)


@router.post("/{attendance_id}/void", response_model=AttendanceResponseDto)
async def void_attendance(
    attendance_id: int,
    payload: AttendanceVoidDto,
    admin: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AttendanceResponseDto:
    return await attendance_service.void(session, attendance_id, payload, admin)
