from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
    verify_password,
)
from app.exceptions.http_exceptions import unauthorized
from app.repos.auth.refresh_tokens_repo import refresh_tokens_repo
from app.repos.users.users_repo import users_repo
from app.schemas.auth.auth_dto import LoginRequestDto, RefreshRequestDto, TokenResponseDto
from sqlalchemy.ext.asyncio import AsyncSession


class AuthService:
    async def login(self, session: AsyncSession, payload: LoginRequestDto) -> TokenResponseDto:
        user = await users_repo.get_by_email(session, payload.email)
        if (
            user is None
            or not user.is_active
            or not verify_password(payload.password, user.password_hash)
        ):
            raise unauthorized("Invalid email or password")
        return await self._issue_tokens(session, user.id, user.role.name)

    async def refresh(self, session: AsyncSession, payload: RefreshRequestDto) -> TokenResponseDto:
        try:
            decoded = decode_token(payload.refresh_token, "refresh")
            user_id = int(str(decoded["sub"]))
        except (KeyError, TypeError, ValueError) as exc:
            raise unauthorized("Invalid refresh token") from exc

        stored_token = await refresh_tokens_repo.get_active_by_hash(
            session, hash_token(payload.refresh_token)
        )
        user = await users_repo.get_by_id(session, user_id)
        if stored_token is None or user is None or not user.is_active:
            raise unauthorized("Invalid refresh token")
        await refresh_tokens_repo.revoke(session, stored_token)
        return await self._issue_tokens(session, user.id, user.role.name)

    async def _issue_tokens(
        self, session: AsyncSession, user_id: int, role_name: str
    ) -> TokenResponseDto:
        access_token = create_access_token(user_id, role_name)
        refresh_token, expires_at = create_refresh_token(user_id)
        await refresh_tokens_repo.create(
            session,
            user_id=user_id,
            token_hash=hash_token(refresh_token),
            expires_at=expires_at,
        )
        await session.commit()
        return TokenResponseDto(access_token=access_token, refresh_token=refresh_token)


auth_service = AuthService()
