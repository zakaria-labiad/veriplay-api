from pydantic import BaseModel, EmailStr, Field


class LoginRequestDto(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class RefreshRequestDto(BaseModel):
    refresh_token: str = Field(min_length=20)


class TokenResponseDto(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
