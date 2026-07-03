from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from app.core.database import Base
from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.auth.users import User


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    name: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default_factory=lambda: datetime.now(UTC)
    )

    users: Mapped[list[User]] = relationship(
        init=False, default_factory=list, back_populates="role"
    )
