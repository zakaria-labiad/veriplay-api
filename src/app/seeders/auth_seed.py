import os

from app.common.enums import RoleName
from app.core.security import hash_password
from app.models.auth.roles import Role
from app.models.auth.users import User
from app.repos.auth.roles_repo import roles_repo
from app.repos.users.users_repo import users_repo
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

DEFAULT_ADMIN_EMAIL = "admin@veriplay.ma"


async def seed_auth(session: AsyncSession) -> tuple[dict[str, Role], User]:
    roles: dict[str, Role] = {}
    for role_name in RoleName:
        role = await roles_repo.get_by_name(session, role_name.value)
        if role is None:
            role = await roles_repo.create(session, role_name.value)
        roles[role_name.value] = role

    admin_email = os.getenv("SEED_ADMIN_EMAIL", DEFAULT_ADMIN_EMAIL)
    existing_admin = await get_seed_user_by_email(session, admin_email)
    if existing_admin is None:
        existing_admin = await users_repo.create(
            session,
            email=admin_email,
            full_name=os.getenv("SEED_ADMIN_NAME", "Yassine El Mansouri"),
            password_hash=hash_password(os.getenv("SEED_ADMIN_PASSWORD", "Admin12345!")),
            role_id=roles[RoleName.ADMIN.value].id,
            phone_number="+212600000001",
            address="Agdal, Rabat, Morocco",
            is_active=True,
        )
    else:
        existing_admin.full_name = os.getenv("SEED_ADMIN_NAME", "Yassine El Mansouri")
        existing_admin.role_id = roles[RoleName.ADMIN.value].id
        existing_admin.phone_number = "+212600000001"
        existing_admin.address = "Agdal, Rabat, Morocco"
        existing_admin.is_active = True
        existing_admin.deleted_at = None
        existing_admin.deleted_by_user_id = None
        existing_admin.delete_reason = None
        await session.flush()

    return roles, existing_admin


async def get_seed_user_by_email(session: AsyncSession, email: str) -> User | None:
    result = await session.execute(select(User).where(User.email == email.strip().lower()))
    return result.scalar_one_or_none()
