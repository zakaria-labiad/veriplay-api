from typing import Annotated

from app.api.dependencies import get_current_user
from app.core.database import get_session
from app.models.auth.users import User
from app.services.media.media_service import media_service
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/media", tags=["media"])


@router.get("/{media_uuid}/content", response_class=FileResponse)
async def get_media_content(
    media_uuid: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> FileResponse:
    path, media = await media_service.get_authorized_content(
        session,
        media_uuid=media_uuid,
        current_user=current_user,
    )
    return FileResponse(
        path,
        media_type=media.mime_type,
        headers={
            "Cache-Control": "private, max-age=300",
        },
    )
