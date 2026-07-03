from typing import Annotated

from app.api.dependencies import get_current_user
from app.core.database import get_session
from app.mappers.users.users_mapper import users_mapper
from app.models.auth.users import User
from app.schemas.auth.auth_dto import LoginRequestDto, RefreshRequestDto, TokenResponseDto
from app.schemas.users.users_dto import CurrentUserDto
from app.services.auth.auth_service import auth_service
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponseDto)
async def login(
    payload: LoginRequestDto,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TokenResponseDto:
    return await auth_service.login(session, payload)


@router.post("/refresh", response_model=TokenResponseDto)
async def refresh(
    payload: RefreshRequestDto,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TokenResponseDto:
    return await auth_service.refresh(session, payload)


@router.get("/me", response_model=CurrentUserDto)
async def me(current_user: Annotated[User, Depends(get_current_user)]) -> CurrentUserDto:
    return CurrentUserDto(**users_mapper.to_response(current_user).model_dump())
