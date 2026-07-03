from app.models.auth.roles import Role
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class RoleRepo:
    async def list_all(self, session: AsyncSession) -> list[Role]:
        result = await session.execute(select(Role).order_by(Role.name))
        return list(result.scalars().all())

    async def get_by_name(self, session: AsyncSession, name: str) -> Role | None:
        result = await session.execute(select(Role).where(Role.name == name))
        return result.scalar_one_or_none()

    async def create(self, session: AsyncSession, name: str) -> Role:
        role = Role(name=name)
        session.add(role)
        await session.flush()
        return role


roles_repo = RoleRepo()
