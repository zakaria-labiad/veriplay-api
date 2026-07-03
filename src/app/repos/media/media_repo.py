from datetime import UTC, datetime

from app.models.media.media import Media
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession


class MediaRepo:
    async def create(self, session: AsyncSession, media: Media) -> Media:
        session.add(media)
        await session.flush()
        return media

    async def get_by_uuid(self, session: AsyncSession, media_uuid: str) -> Media | None:
        result = await session.execute(
            select(Media).where(
                Media.uuid == media_uuid,
                Media.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def list_for_models(
        self,
        session: AsyncSession,
        *,
        model_type: str,
        model_ids: list[int],
        collection_name: str,
    ) -> list[Media]:
        if not model_ids:
            return []
        result = await session.execute(
            select(Media)
            .where(
                Media.model_type == model_type,
                Media.model_id.in_(model_ids),
                Media.collection_name == collection_name,
                Media.deleted_at.is_(None),
            )
            .order_by(Media.order_column, Media.created_at)
        )
        return list(result.scalars().all())

    async def soft_delete_for_model(
        self,
        session: AsyncSession,
        *,
        model_type: str,
        model_id: int,
        collection_name: str,
        deleted_by_user_id: int,
    ) -> None:
        await session.execute(
            update(Media)
            .where(
                Media.model_type == model_type,
                Media.model_id == model_id,
                Media.collection_name == collection_name,
                Media.deleted_at.is_(None),
            )
            .values(
                deleted_at=datetime.now(UTC),
                deleted_by_user_id=deleted_by_user_id,
                delete_reason="Replaced by a newer upload",
            )
        )
        await session.flush()


media_repo = MediaRepo()
