from typing import Annotated

from app.api.dependencies import require_roles
from app.common.enums import RoleName
from app.core.database import get_session
from app.models.auth.users import User
from app.schemas.users.users_dto import (
    UserCreateDto,
    UserDetailResponseDto,
    UserPasswordResetDto,
    UserResponseDto,
    UserUpdateDto,
)
from app.services.users.users_service import users_service
from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/users", tags=["users"])

Administrative = Depends(require_roles(RoleName.ADMIN, RoleName.SUB_ADMIN))
AdminOrManager = Depends(
    require_roles(RoleName.ADMIN, RoleName.SUB_ADMIN, RoleName.MANAGER)
)


@router.get("", response_model=list[UserDetailResponseDto])
async def list_users(
    administrative_user: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
    role_name: str | None = None,
    created_by_user_id: int | None = None,
    search: str | None = None,
    is_active: bool | None = None,
    sort_by: str | None = None,
    sort_dir: str | None = None,
) -> list[UserDetailResponseDto]:
    if (
        administrative_user.role.name == RoleName.SUB_ADMIN.value
        and role_name in {RoleName.ADMIN.value, RoleName.SUB_ADMIN.value}
    ):
        return []
    users = await users_service.list_users(
        session,
        role_name=role_name,
        created_by_user_id=created_by_user_id,
        search=search,
        is_active=is_active,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )
    if administrative_user.role.name == RoleName.SUB_ADMIN.value:
        return [
            user
            for user in users
            if user.role.name not in {RoleName.ADMIN.value, RoleName.SUB_ADMIN.value}
        ]
    return users


@router.get("/players", response_model=list[UserResponseDto])
async def list_players(
    _: Annotated[User, AdminOrManager],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[UserResponseDto]:
    return await users_service.list_players(session)


@router.post("", response_model=UserResponseDto, status_code=201)
async def create_user(
    payload: UserCreateDto,
    administrative_user: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponseDto:
    return await users_service.create_user(session, payload, administrative_user)


@router.get("/{user_id}", response_model=UserDetailResponseDto)
async def get_user(
    user_id: int,
    administrative_user: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserDetailResponseDto:
    return await users_service.get_user_detail(
        session,
        user_id,
        administrative_user,
    )


@router.patch("/{user_id}", response_model=UserResponseDto)
async def update_user(
    user_id: int,
    payload: UserUpdateDto,
    administrative_user: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponseDto:
    return await users_service.update_user(
        session,
        user_id,
        payload,
        administrative_user,
    )


@router.put("/{user_id}/photo", response_model=UserDetailResponseDto)
async def replace_player_photo(
    user_id: int,
    photo: Annotated[UploadFile, File()],
    admin: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserDetailResponseDto:
    return await users_service.replace_player_photo(
        session,
        user_id=user_id,
        uploader=admin,
        upload=photo,
    )


@router.post("/{user_id}/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_user_password(
    user_id: int,
    payload: UserPasswordResetDto,
    administrative_user: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await users_service.reset_password(
        session,
        user_id,
        payload,
        administrative_user,
    )


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    admin: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await users_service.delete_user(session, user_id, admin)


@router.post("/{user_id}/restore", response_model=UserDetailResponseDto)
async def restore_user(
    user_id: int,
    administrative_user: Annotated[User, Administrative],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserDetailResponseDto:
    return await users_service.restore_user(session, user_id, administrative_user)
