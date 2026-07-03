from datetime import UTC, datetime

from app.models.auth.refresh_tokens import RefreshToken
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class RefreshTokenRepo:
    async def create(
        self, session: AsyncSession, *, user_id: int, token_hash: str, expires_at: datetime
    ) -> RefreshToken:
        refresh_token = RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        session.add(refresh_token)
        await session.flush()
        return refresh_token

    async def get_active_by_hash(
        self, session: AsyncSession, token_hash: str
    ) -> RefreshToken | None:
        result = await session.execute(
            select(RefreshToken).where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > datetime.now(UTC),
            )
        )
        return result.scalar_one_or_none()

    async def revoke(self, session: AsyncSession, refresh_token: RefreshToken) -> None:
        refresh_token.revoked_at = datetime.now(UTC)
        await session.flush()


refresh_tokens_repo = RefreshTokenRepo()
