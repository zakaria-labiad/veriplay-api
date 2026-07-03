from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from app.common.enums import AttendanceStatus, Checkpoint, ReviewStatus
from app.core.database import Base
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.auth.users import User
    from app.models.matches.matches import Match


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"
    __table_args__ = (
        Index(
            "uq_attendance_match_player_checkpoint",
            "match_id",
            "player_id",
            "checkpoint",
            unique=True,
            sqlite_where=text("voided_at IS NULL"),
            postgresql_where=text("voided_at IS NULL"),
        ),
        CheckConstraint(
            "review_status != 'REJECTED' OR "
            "(review_note IS NOT NULL AND length(trim(review_note)) > 0)",
            name="ck_attendance_rejected_review_note",
        ),
    )

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"), nullable=False, index=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    checkpoint: Mapped[Checkpoint] = mapped_column(Enum(Checkpoint), nullable=False)
    photo_path: Mapped[str | None] = mapped_column(
        String(500), init=False, default=None
    )
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    calculated_distance: Mapped[float] = mapped_column(Float, nullable=False)
    validation_status: Mapped[AttendanceStatus] = mapped_column(
        Enum(AttendanceStatus), nullable=False
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default_factory=lambda: datetime.now(UTC), index=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(String(255), default=None)
    review_status: Mapped[ReviewStatus] = mapped_column(
        Enum(ReviewStatus), default=ReviewStatus.PENDING, nullable=False, index=True
    )
    review_note: Mapped[str | None] = mapped_column(Text, default=None)
    reviewed_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), default=None, index=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )
    voided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None, index=True
    )
    voided_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), default=None, index=True
    )
    void_reason: Mapped[str | None] = mapped_column(Text, default=None)

    match: Mapped[Match] = relationship(init=False, back_populates="attendance_records")
    player: Mapped[User] = relationship(init=False, foreign_keys=[player_id])
