from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from app.core.database import Base
from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column


class Media(Base):
    __tablename__ = "media"
    __table_args__ = (
        CheckConstraint(
            "model_type IN ('attendance_record', 'user', 'match')",
            name="ck_media_model_type",
        ),
        Index(
            "ix_media_owner_collection_active",
            "model_type",
            "model_id",
            "collection_name",
            "deleted_at",
        ),
    )

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    model_type: Mapped[str] = mapped_column(String(40), nullable=False)
    model_id: Mapped[int] = mapped_column(Integer, nullable=False)
    collection_name: Mapped[str] = mapped_column(String(120), nullable=False)
    original_file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    relative_path: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str | None] = mapped_column(String(64), default=None, index=True)
    uuid: Mapped[str] = mapped_column(
        String(36), default_factory=lambda: str(uuid4()), unique=True, nullable=False, index=True
    )
    disk: Mapped[str] = mapped_column(String(40), default="private", nullable=False)
    order_column: Mapped[int | None] = mapped_column(Integer, default=None)
    uploaded_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), default=None, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default_factory=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default_factory=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None, index=True
    )
    deleted_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), default=None, index=True
    )
    delete_reason: Mapped[str | None] = mapped_column(String(500), default=None)
