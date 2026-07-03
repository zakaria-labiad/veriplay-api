from app.models.media.media import Media
from app.schemas.media.media_dto import MediaResponseDto


class MediaMapper:
    def to_response(self, media: Media) -> MediaResponseDto:
        return MediaResponseDto(
            uuid=media.uuid,
            original_file_name=media.original_file_name,
            mime_type=media.mime_type,
            size_bytes=media.size_bytes,
            url=f"/media/{media.uuid}/content",
        )


media_mapper = MediaMapper()
