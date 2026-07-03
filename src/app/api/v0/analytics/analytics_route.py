from datetime import date, datetime, timedelta
from typing import Annotated

from app.api.dependencies import require_roles
from app.common.enums import RoleName
from app.common.time import MATCH_TIMEZONE
from app.core.database import get_session
from app.models.auth.users import User
from app.schemas.analytics.analytics_dto import (
    AdminDashboardResponseDto,
    AnalyticsDateRangeDto,
)
from app.services.analytics.analytics_service import analytics_service
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/analytics", tags=["analytics"])


def get_analytics_date_range(
    date_from: date | None = None,
    date_to: date | None = None,
) -> AnalyticsDateRangeDto:
    today = datetime.now(MATCH_TIMEZONE).date()
    resolved_to = date_to or today
    resolved_from = date_from or (resolved_to - timedelta(days=29))
    try:
        return AnalyticsDateRangeDto(
            date_from=resolved_from,
            date_to=resolved_to,
        )
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="analytics.errors.invalid_date_range",
        ) from exc


@router.get("/admin-dashboard", response_model=AdminDashboardResponseDto)
async def get_admin_dashboard(
    filters: Annotated[AnalyticsDateRangeDto, Depends(get_analytics_date_range)],
    _: Annotated[
        User,
        Depends(require_roles(RoleName.ADMIN, RoleName.SUB_ADMIN)),
    ],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AdminDashboardResponseDto:
    return await analytics_service.get_admin_dashboard(session, filters)
