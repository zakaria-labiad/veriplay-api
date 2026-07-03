from datetime import UTC, datetime

from app.common.enums import RoleName
from app.core.security import hash_password
from app.exceptions.http_exceptions import bad_request, conflict, forbidden, not_found
from app.mappers.users.users_mapper import users_mapper
from app.models.auth.refresh_tokens import RefreshToken
from app.models.auth.users import User
from app.models.matches.match_players import MatchPlayer
from app.repos.auth.roles_repo import roles_repo
from app.repos.users.users_repo import users_repo
from app.schemas.users.users_dto import (
    UserCreateDto,
    UserDetailResponseDto,
    UserPasswordResetDto,
    UserResponseDto,
    UserUpdateDto,
)
from app.services.media.media_service import media_service
from fastapi import UploadFile
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession


class UserService:
    async def list_users(
        self,
        session: AsyncSession,
        *,
        role_name: str | None = None,
        created_by_user_id: int | None = None,
        search: str | None = None,
        is_active: bool | None = None,
        sort_by: str | None = None,
        sort_dir: str | None = None,
    ) -> list[UserDetailResponseDto]:
        users = await users_repo.list_all(
            session,
            role_name=role_name,
            created_by_user_id=created_by_user_id,
            search=search,
            is_active=is_active,
        )
        sorters = {
            "full_name": lambda user: user.full_name.lower(),
            "email": lambda user: user.email.lower(),
            "created_at": lambda user: user.created_at,
        }
        if sort_by in sorters and sort_dir in {"asc", "desc"}:
            users = sorted(users, key=sorters[sort_by], reverse=sort_dir == "desc")
        photos = await media_service.list_user_profile_photos(
            session, [user.id for user in users]
        )
        return [
            users_mapper.to_detail_response(user, photos.get(user.id)) for user in users
        ]

    async def list_players(self, session: AsyncSession) -> list[UserResponseDto]:
        users = await users_repo.list_by_role_name(session, RoleName.PLAYER.value)
        photos = await media_service.list_user_profile_photos(
            session, [user.id for user in users]
        )
        return [users_mapper.to_response(user, photos.get(user.id)) for user in users]

    async def create_user(
        self,
        session: AsyncSession,
        payload: UserCreateDto,
        created_by: User | None = None,
    ) -> UserResponseDto:
        if created_by is not None:
            self._ensure_role_is_manageable(created_by, payload.role_name)
        if payload.role_name == RoleName.ADMIN.value:
            raise bad_request("The primary admin account cannot be created")
        role = await roles_repo.get_by_name(session, payload.role_name)
        if role is None:
            raise bad_request("Unknown role")
        if await users_repo.get_by_email(session, payload.email):
            raise conflict("A user with this email already exists")
        user = await users_repo.create(
            session,
            email=payload.email,
            full_name=payload.full_name,
            password_hash=hash_password(payload.password),
            role_id=role.id,
            created_by_user_id=created_by.id if created_by else None,
            phone_number=payload.phone_number,
            address=payload.address,
            is_active=payload.is_active,
        )
        await session.commit()
        return users_mapper.to_response(user)

    async def get_user_detail(
        self,
        session: AsyncSession,
        user_id: int,
        requested_by: User | None = None,
    ) -> UserDetailResponseDto:
        user = await users_repo.get_by_id(session, user_id)
        if user is None:
            raise not_found("User not found")
        if requested_by is not None:
            self._ensure_user_is_manageable(requested_by, user)
        photos = await media_service.list_user_profile_photos(session, [user.id])
        return users_mapper.to_detail_response(user, photos.get(user.id))

    async def replace_player_photo(
        self,
        session: AsyncSession,
        *,
        user_id: int,
        uploader: User,
        upload: UploadFile,
    ) -> UserDetailResponseDto:
        user = await users_repo.get_by_id(session, user_id)
        if user is None:
            raise not_found("User not found")
        if user.role.name != RoleName.PLAYER.value:
            raise bad_request("Profile photos can only be assigned to players")
        photo = await media_service.replace_user_profile_photo(
            session,
            user_id=user.id,
            uploader_id=uploader.id,
            upload=upload,
        )
        try:
            await session.commit()
        except Exception:
            await session.rollback()
            media_service.remove_private_content(photo)
            raise
        return users_mapper.to_detail_response(user, photo)

    async def update_user(
        self,
        session: AsyncSession,
        user_id: int,
        payload: UserUpdateDto,
        updated_by: User,
    ) -> UserResponseDto:
        user = await users_repo.get_by_id(session, user_id)
        if user is None:
            raise not_found("User not found")
        self._ensure_user_is_manageable(updated_by, user)
        if (
            payload.role_name == RoleName.ADMIN.value
            and user.role.name != RoleName.ADMIN.value
        ):
            raise bad_request("The primary admin account cannot be created")
        if user.role.name == RoleName.ADMIN.value:
            if payload.role_name not in {None, RoleName.ADMIN.value}:
                raise bad_request("The primary admin role cannot be changed")
            if payload.is_active is False:
                raise bad_request("The primary admin account cannot be deactivated")
        if payload.full_name is not None:
            user.full_name = payload.full_name
        if payload.role_name is not None:
            role = await roles_repo.get_by_name(session, payload.role_name)
            if role is None:
                raise bad_request("Unknown role")
            user.role_id = role.id
        if "phone_number" in payload.model_fields_set:
            user.phone_number = payload.phone_number
        if "address" in payload.model_fields_set:
            user.address = payload.address
        if payload.is_active is not None:
            user.is_active = payload.is_active
        await session.commit()
        refreshed = await users_repo.get_by_id(session, user.id)
        if refreshed is None:
            raise not_found("User not found")
        return users_mapper.to_response(refreshed)

    async def reset_password(
        self,
        session: AsyncSession,
        user_id: int,
        payload: UserPasswordResetDto,
        reset_by: User | None = None,
    ) -> None:
        user = await users_repo.get_by_id(session, user_id)
        if user is None:
            raise not_found("User not found")
        if reset_by is not None:
            self._ensure_user_is_manageable(reset_by, user)

        user.password_hash = hash_password(payload.password)
        await session.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(UTC))
        )
        await session.commit()

    async def delete_user(
        self, session: AsyncSession, user_id: int, deleted_by: User
    ) -> None:
        user = await users_repo.get_by_id(session, user_id)
        if user is None:
            raise not_found("User not found")
        self._ensure_user_is_manageable(deleted_by, user)
        if user.role.name == RoleName.ADMIN.value:
            raise bad_request("The primary admin account cannot be deleted")
        if user.id == deleted_by.id:
            raise bad_request("You cannot delete your own account")
        await session.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(UTC))
        )
        await session.execute(
            update(MatchPlayer)
            .where(
                MatchPlayer.player_id == user.id,
                MatchPlayer.removed_at.is_(None),
            )
            .values(
                removed_at=datetime.now(UTC),
                removed_by_user_id=deleted_by.id,
            )
        )
        await users_repo.soft_delete(
            session,
            user,
            deleted_by_user_id=deleted_by.id,
        )
        await session.commit()

    async def restore_user(
        self,
        session: AsyncSession,
        user_id: int,
        restored_by: User,
    ) -> UserDetailResponseDto:
        user = await users_repo.get_by_id(session, user_id, include_deleted=True)
        if user is None or user.deleted_at is None:
            raise not_found("Deleted user not found")
        self._ensure_user_is_manageable(restored_by, user)
        user.deleted_at = None
        user.deleted_by_user_id = None
        user.delete_reason = None
        user.is_active = True
        await session.commit()
        photos = await media_service.list_user_profile_photos(session, [user.id])
        return users_mapper.to_detail_response(user, photos.get(user.id))

    @staticmethod
    def _ensure_role_is_manageable(actor: User, role_name: str) -> None:
        if actor.role.name == RoleName.SUB_ADMIN.value and role_name in {
            RoleName.ADMIN.value,
            RoleName.SUB_ADMIN.value,
        }:
            raise forbidden("Sub-admins cannot manage administrative accounts")

    def _ensure_user_is_manageable(self, actor: User, user: User) -> None:
        self._ensure_role_is_manageable(actor, user.role.name)


users_service = UserService()
