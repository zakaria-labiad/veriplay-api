from __future__ import annotations

from hashlib import sha256
from os import replace
from pathlib import Path
from struct import unpack
from uuid import uuid4

from app.common.enums import RoleName
from app.core.config import get_settings
from app.exceptions.http_exceptions import bad_request, forbidden, not_found
from app.models.auth.users import User
from app.models.media.media import Media
from app.repos.attendance.attendance_repo import attendance_repo
from app.repos.media.media_repo import media_repo
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

ATTENDANCE_MODEL_TYPE = "attendance_record"
ATTENDANCE_COLLECTION = "attendance_photo"
USER_MODEL_TYPE = "user"
USER_PROFILE_COLLECTION = "profile_photo"
MAX_PROFILE_IMAGE_PIXELS = 25_000_000


class MediaService:
    async def store_attendance_photo(
        self,
        session: AsyncSession,
        *,
        attendance_id: int,
        uploader_id: int,
        upload: UploadFile,
    ) -> Media:
        content = await upload.read()
        settings = get_settings()
        if not content:
            raise bad_request("Attendance photo is empty")
        if len(content) > settings.max_upload_bytes:
            raise bad_request("Attendance photo exceeds the maximum allowed size")

        mime_type, extension = self._detect_image(content)
        media_uuid = str(uuid4())
        stored_file_name = f"{media_uuid}{extension}"
        relative_path = (
            Path(ATTENDANCE_MODEL_TYPE) / str(attendance_id) / stored_file_name
        )
        destination = settings.upload_dir / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)

        media = Media(
            model_type=ATTENDANCE_MODEL_TYPE,
            model_id=attendance_id,
            collection_name=ATTENDANCE_COLLECTION,
            original_file_name=Path(upload.filename or "attendance-photo").name[:255],
            stored_file_name=stored_file_name,
            relative_path=relative_path.as_posix(),
            mime_type=mime_type,
            size_bytes=len(content),
            sha256=sha256(content).hexdigest(),
            uuid=media_uuid,
            uploaded_by_user_id=uploader_id,
            order_column=0,
        )
        try:
            return await media_repo.create(session, media)
        except Exception:
            destination.unlink(missing_ok=True)
            raise

    async def replace_user_profile_photo(
        self,
        session: AsyncSession,
        *,
        user_id: int,
        uploader_id: int,
        upload: UploadFile,
    ) -> Media:
        content = await self._read_upload(upload, label="Player photo")
        mime_type, extension = self._detect_profile_image(content)
        media_uuid = str(uuid4())
        stored_file_name = f"{media_uuid}{extension}"
        relative_path = Path(USER_MODEL_TYPE) / str(user_id) / stored_file_name
        destination = get_settings().upload_dir / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary_destination = destination.with_suffix(f"{destination.suffix}.tmp")
        temporary_destination.write_bytes(content)
        replace(temporary_destination, destination)

        media = Media(
            model_type=USER_MODEL_TYPE,
            model_id=user_id,
            collection_name=USER_PROFILE_COLLECTION,
            original_file_name=Path(upload.filename or "player-photo").name[:255],
            stored_file_name=stored_file_name,
            relative_path=relative_path.as_posix(),
            mime_type=mime_type,
            size_bytes=len(content),
            sha256=sha256(content).hexdigest(),
            uuid=media_uuid,
            uploaded_by_user_id=uploader_id,
            order_column=0,
        )
        try:
            await media_repo.soft_delete_for_model(
                session,
                model_type=USER_MODEL_TYPE,
                model_id=user_id,
                collection_name=USER_PROFILE_COLLECTION,
                deleted_by_user_id=uploader_id,
            )
            return await media_repo.create(session, media)
        except Exception:
            destination.unlink(missing_ok=True)
            raise

    async def list_attendance_photos(
        self, session: AsyncSession, attendance_ids: list[int]
    ) -> dict[int, Media]:
        media = await media_repo.list_for_models(
            session,
            model_type=ATTENDANCE_MODEL_TYPE,
            model_ids=attendance_ids,
            collection_name=ATTENDANCE_COLLECTION,
        )
        return {item.model_id: item for item in media}

    async def list_user_profile_photos(
        self, session: AsyncSession, user_ids: list[int]
    ) -> dict[int, Media]:
        media = await media_repo.list_for_models(
            session,
            model_type=USER_MODEL_TYPE,
            model_ids=user_ids,
            collection_name=USER_PROFILE_COLLECTION,
        )
        return {item.model_id: item for item in media}

    async def get_authorized_content(
        self,
        session: AsyncSession,
        *,
        media_uuid: str,
        current_user: User,
    ) -> tuple[Path, Media]:
        media = await media_repo.get_by_uuid(session, media_uuid)
        if media is None:
            raise not_found("Media not found")

        if media.model_type == ATTENDANCE_MODEL_TYPE:
            record = await attendance_repo.get_by_id(session, media.model_id)
            if record is None:
                raise not_found("Media owner not found")
            privileged_roles = {
                RoleName.ADMIN.value,
                RoleName.SUB_ADMIN.value,
                RoleName.MANAGER.value,
            }
            if (
                current_user.role.name not in privileged_roles
                and record.player_id != current_user.id
            ):
                raise forbidden("You cannot access this attendance photo")
        elif media.model_type != USER_MODEL_TYPE and current_user.role.name not in {
            RoleName.ADMIN.value,
            RoleName.SUB_ADMIN.value,
        }:
            raise forbidden("You cannot access this media")

        path = self._resolve_path(media)
        if not path.is_file():
            raise not_found("Media file not found")
        return path, media

    def _resolve_path(self, media: Media) -> Path:
        if media.disk == "private":
            return get_settings().upload_dir / media.relative_path
        legacy_path = Path(media.relative_path)
        return legacy_path if legacy_path.is_absolute() else Path.cwd() / legacy_path

    def remove_private_content(self, media: Media) -> None:
        if media.disk == "private":
            self._resolve_path(media).unlink(missing_ok=True)

    async def _read_upload(self, upload: UploadFile, *, label: str) -> bytes:
        settings = get_settings()
        content = await upload.read(settings.max_upload_bytes + 1)
        if not content:
            raise bad_request(f"{label} is empty")
        if len(content) > settings.max_upload_bytes:
            raise bad_request(f"{label} exceeds the maximum allowed size")
        return content

    def _detect_profile_image(self, content: bytes) -> tuple[str, str]:
        mime_type, extension = self._detect_image(content)
        width, height = self._image_dimensions(content, mime_type)
        if width <= 0 or height <= 0:
            raise bad_request("Player photo has invalid dimensions")
        if width * height > MAX_PROFILE_IMAGE_PIXELS:
            raise bad_request("Player photo dimensions are too large")
        return mime_type, extension

    def _image_dimensions(self, content: bytes, mime_type: str) -> tuple[int, int]:
        try:
            if mime_type == "image/png":
                if (
                    len(content) < 45
                    or content[12:16] != b"IHDR"
                    or not content.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82")
                ):
                    raise ValueError
                return unpack(">II", content[16:24])
            if mime_type == "image/jpeg":
                if not content.endswith(b"\xff\xd9"):
                    raise ValueError
                return self._jpeg_dimensions(content)
            if mime_type == "image/webp":
                if len(content) < 20 or int.from_bytes(content[4:8], "little") + 8 > len(content):
                    raise ValueError
                return self._webp_dimensions(content)
        except (IndexError, ValueError):
            pass
        raise bad_request("Player photo is not a valid JPEG, PNG, or WebP image")

    def _jpeg_dimensions(self, content: bytes) -> tuple[int, int]:
        offset = 2
        start_of_frame_markers = {
            *range(0xC0, 0xC4),
            *range(0xC5, 0xC8),
            *range(0xC9, 0xCC),
            *range(0xCD, 0xD0),
        }
        while offset + 4 <= len(content):
            if content[offset] != 0xFF:
                raise ValueError
            marker = content[offset + 1]
            offset += 2
            if marker in {0xD8, 0xD9}:
                continue
            segment_length = unpack(">H", content[offset : offset + 2])[0]
            if segment_length < 2 or offset + segment_length > len(content):
                raise ValueError
            if marker in start_of_frame_markers:
                if segment_length < 7:
                    raise ValueError
                height, width = unpack(">HH", content[offset + 3 : offset + 7])
                return width, height
            offset += segment_length
        raise ValueError

    def _webp_dimensions(self, content: bytes) -> tuple[int, int]:
        chunk_type = content[12:16]
        if chunk_type == b"VP8X" and len(content) >= 30:
            width = 1 + int.from_bytes(content[24:27], "little")
            height = 1 + int.from_bytes(content[27:30], "little")
            return width, height
        if chunk_type == b"VP8 " and len(content) >= 30 and content[23:26] == b"\x9d\x01\x2a":
            width, height = unpack("<HH", content[26:30])
            return width & 0x3FFF, height & 0x3FFF
        if chunk_type == b"VP8L" and len(content) >= 25 and content[20] == 0x2F:
            bits = int.from_bytes(content[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        raise ValueError

    def _detect_image(self, content: bytes) -> tuple[str, str]:
        if content.startswith(b"\xff\xd8\xff"):
            return "image/jpeg", ".jpg"
        if content.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png", ".png"
        if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
            return "image/webp", ".webp"
        raise bad_request("Attendance photo must be a JPEG, PNG, or WebP image")


media_service = MediaService()
