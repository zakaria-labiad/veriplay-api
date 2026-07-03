from app.mappers.media.media_mapper import media_mapper
from app.models.auth.roles import Role
from app.models.auth.users import User
from app.models.media.media import Media
from app.schemas.users.users_dto import RoleResponseDto, UserDetailResponseDto, UserResponseDto


class UserMapper:
    def to_role_response(self, role: Role) -> RoleResponseDto:
        return RoleResponseDto(id=role.id, name=role.name)

    def to_response(self, user: User, photo: Media | None = None) -> UserResponseDto:
        return UserResponseDto(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=self.to_role_response(user.role),
            is_active=user.is_active,
            created_at=user.created_at,
            photo=media_mapper.to_response(photo) if photo else None,
        )

    def to_detail_response(self, user: User, photo: Media | None = None) -> UserDetailResponseDto:
        return UserDetailResponseDto(
            **self.to_response(user, photo).model_dump(),
            phone_number=user.phone_number,
            address=user.address,
        )


users_mapper = UserMapper()
