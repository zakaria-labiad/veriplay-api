from pydantic import BaseModel


class MediaResponseDto(BaseModel):
    uuid: str
    original_file_name: str
    mime_type: str
    size_bytes: int
    url: str
