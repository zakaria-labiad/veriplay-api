from base64 import b64decode
from importlib import import_module
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from app.services.media.media_service import media_service
from fastapi import HTTPException, UploadFile

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"test-image-content"
VALID_PNG_BYTES = b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUB"
    "AScY42YAAAAASUVORK5CYII="
)
media_service_module = import_module("app.services.media.media_service")


@pytest.mark.asyncio
async def test_attendance_photo_is_stored_under_private_upload_root(
    monkeypatch, tmp_path
) -> None:
    settings = SimpleNamespace(upload_dir=tmp_path, max_upload_bytes=1_024)
    create_media = AsyncMock(side_effect=lambda _session, media: media)
    monkeypatch.setattr(media_service_module, "get_settings", lambda: settings)
    monkeypatch.setattr(media_service_module.media_repo, "create", create_media)
    upload = UploadFile(filename="../../unsafe.png", file=BytesIO(PNG_BYTES))

    media = await media_service.store_attendance_photo(
        SimpleNamespace(),
        attendance_id=42,
        uploader_id=7,
        upload=upload,
    )

    assert media.disk == "private"
    assert media.original_file_name == "unsafe.png"
    assert media.relative_path.startswith("attendance_record/42/")
    assert (tmp_path / media.relative_path).read_bytes() == PNG_BYTES


@pytest.mark.asyncio
async def test_attendance_photo_rejects_non_image(monkeypatch, tmp_path) -> None:
    settings = SimpleNamespace(upload_dir=tmp_path, max_upload_bytes=1_024)
    monkeypatch.setattr(media_service_module, "get_settings", lambda: settings)
    upload = UploadFile(filename="payload.txt", file=BytesIO(b"not-an-image"))

    with pytest.raises(HTTPException, match="JPEG, PNG, or WebP"):
        await media_service.store_attendance_photo(
            SimpleNamespace(),
            attendance_id=42,
            uploader_id=7,
            upload=upload,
        )


@pytest.mark.asyncio
async def test_player_photo_is_validated_and_stored_by_user_id(
    monkeypatch, tmp_path
) -> None:
    settings = SimpleNamespace(upload_dir=tmp_path, max_upload_bytes=1_024)
    create_media = AsyncMock(side_effect=lambda _session, media: media)
    soft_delete = AsyncMock()
    monkeypatch.setattr(media_service_module, "get_settings", lambda: settings)
    monkeypatch.setattr(media_service_module.media_repo, "create", create_media)
    monkeypatch.setattr(
        media_service_module.media_repo,
        "soft_delete_for_model",
        soft_delete,
    )
    upload = UploadFile(filename="../../player.jpeg", file=BytesIO(VALID_PNG_BYTES))

    media = await media_service.replace_user_profile_photo(
        SimpleNamespace(),
        user_id=42,
        uploader_id=7,
        upload=upload,
    )

    assert media.mime_type == "image/png"
    assert media.original_file_name == "player.jpeg"
    assert media.relative_path.startswith("user/42/")
    assert media.relative_path.endswith(".png")
    assert (tmp_path / media.relative_path).read_bytes() == VALID_PNG_BYTES
    soft_delete.assert_awaited_once()


@pytest.mark.asyncio
async def test_player_photo_rejects_truncated_image(monkeypatch, tmp_path) -> None:
    settings = SimpleNamespace(upload_dir=tmp_path, max_upload_bytes=1_024)
    monkeypatch.setattr(media_service_module, "get_settings", lambda: settings)
    upload = UploadFile(
        filename="truncated.png",
        file=BytesIO(b"\x89PNG\r\n\x1a\n" + b"\x00" * 20),
    )

    with pytest.raises(HTTPException, match="not a valid"):
        await media_service.replace_user_profile_photo(
            SimpleNamespace(),
            user_id=42,
            uploader_id=7,
            upload=upload,
        )
