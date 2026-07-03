from datetime import UTC, datetime

from app.models.auth.users import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


class UserRepo:
    async def list_all(
        self,
        session: AsyncSession,
        *,
        role_name: str | None = None,
        created_by_user_id: int | None = None,
        search: str | None = None,
        is_active: bool | None = None,
    ) -> list[User]:
        query = (
            select(User)
            .options(selectinload(User.role))
            .where(User.deleted_at.is_(None))
            .order_by(User.created_at.desc())
        )
        if role_name is not None:
            query = query.where(User.role.has(name=role_name))
        if created_by_user_id is not None:
            query = query.where(User.created_by_user_id == created_by_user_id)
        if search:
            term = f"%{search.strip()}%"
            query = query.where(User.full_name.ilike(term) | User.email.ilike(term))
        if is_active is not None:
            query = query.where(User.is_active.is_(is_active))
        result = await session.execute(query)
        return list(result.scalars().all())

    async def get_by_id(
        self, session: AsyncSession, user_id: int, *, include_deleted: bool = False
    ) -> User | None:
        query = select(User).options(selectinload(User.role)).where(User.id == user_id)
        if not include_deleted:
            query = query.where(User.deleted_at.is_(None))
        result = await session.execute(
            query
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, session: AsyncSession, email: str) -> User | None:
        result = await session.execute(
            select(User).options(selectinload(User.role)).where(User.email == email.lower())
            .where(User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    async def list_by_role_name(self, session: AsyncSession, role_name: str) -> list[User]:
        result = await session.execute(
            select(User)
            .join(User.role)
            .options(selectinload(User.role))
            .where(User.role.has(name=role_name), User.is_active.is_(True))
            .where(User.deleted_at.is_(None))
            .order_by(User.full_name)
        )
        return list(result.scalars().all())

    async def create(
        self,
        session: AsyncSession,
        *,
        email: str,
        full_name: str,
        password_hash: str,
        role_id: int,
        created_by_user_id: int | None = None,
        is_active: bool,
        phone_number: str | None = None,
        address: str | None = None,
    ) -> User:
        user = User(
            email=email.lower(),
            full_name=full_name,
            password_hash=password_hash,
            role_id=role_id,
            created_by_user_id=created_by_user_id,
            phone_number=phone_number,
            address=address,
            is_active=is_active,
        )
        session.add(user)
        await session.flush()
        await session.refresh(user, attribute_names=["role"])
        return user

    async def soft_delete(
        self,
        session: AsyncSession,
        user: User,
        *,
        deleted_by_user_id: int,
        reason: str | None = None,
    ) -> None:
        user.deleted_at = datetime.now(UTC)
        user.deleted_by_user_id = deleted_by_user_id
        user.delete_reason = reason
        user.is_active = False
        await session.flush()


users_repo = UserRepo()
