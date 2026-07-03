from datetime import datetime

from app.schemas.media.media_dto import MediaResponseDto
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

PHONE_PATTERN = r"^\+[1-9]\d{7,14}$"


class UserCreateDto(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    role_name: str
    phone_number: str | None = Field(default=None, pattern=PHONE_PATTERN)
    address: str | None = Field(default=None, max_length=500)
    is_active: bool = True

    @field_validator("phone_number", "address", mode="before")
    @classmethod
    def blank_to_none(cls, value: object) -> object:
        return None if isinstance(value, str) and not value.strip() else value


class UserUpdateDto(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    role_name: str | None = None
    phone_number: str | None = Field(default=None, pattern=PHONE_PATTERN)
    address: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None

    @field_validator("phone_number", "address", mode="before")
    @classmethod
    def blank_to_none(cls, value: object) -> object:
        return None if isinstance(value, str) and not value.strip() else value


class UserPasswordResetDto(BaseModel):
    password: str = Field(min_length=8, max_length=128)


class RoleResponseDto(BaseModel):
    id: int
    name: str


class UserResponseDto(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: RoleResponseDto
    is_active: bool
    created_at: datetime
    photo: MediaResponseDto | None = None


class UserDetailResponseDto(UserResponseDto):
    phone_number: str | None
    address: str | None


class CurrentUserDto(UserResponseDto):
    pass
