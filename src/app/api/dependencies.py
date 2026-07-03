from typing import Annotated

from app.common.enums import RoleName
from app.core.database import get_session
from app.core.security import decode_token
from app.exceptions.http_exceptions import forbidden, unauthorized
from app.models.auth.users import User
from app.repos.users.users_repo import users_repo
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> User:
    if credentials is None:
        raise unauthorized()
    try:
        payload = decode_token(credentials.credentials, "access")
        user_id = int(str(payload["sub"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise unauthorized("Invalid access token") from exc
    user = await users_repo.get_by_id(session, user_id)
    if user is None or not user.is_active:
        raise unauthorized("Inactive or missing user")
    return user


def require_roles(*role_names: RoleName):
    async def dependency(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        if current_user.role.name not in {role.value for role in role_names}:
            raise forbidden()
        return current_user

    return dependency
