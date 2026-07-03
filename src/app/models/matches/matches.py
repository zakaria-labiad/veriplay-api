from __future__ import annotations

from datetime import UTC, date, datetime, time
from typing import TYPE_CHECKING

from app.common.time import attendance_window_buffer_minutes
from app.core.database import Base
from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Time, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.attendance.attendance_records import AttendanceRecord
    from app.models.auth.users import User
    from app.models.matches.match_players import MatchPlayer


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    opponent: Mapped[str] = mapped_column(String(160), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    start_time: Mapped[time] = mapped_column(Time(timezone=False), nullable=False)
    end_time: Mapped[time] = mapped_column(Time(timezone=False), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    zone_radius_meters: Mapped[int] = mapped_column(
        Integer, default=100, server_default=text("100"), nullable=False
    )
    attendance_buffer_minutes: Mapped[int] = mapped_column(
        Integer,
        default_factory=attendance_window_buffer_minutes,
        server_default=text("10"),
        nullable=False,
    )
    manager_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), default=None, index=True)
    created_by_user_id: Mapped[int | None] = mapped_column(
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

    manager: Mapped[User | None] = relationship(init=False, foreign_keys=[manager_id])
    players: Mapped[list[MatchPlayer]] = relationship(
        init=False, default_factory=list, back_populates="match"
    )
    attendance_records: Mapped[list[AttendanceRecord]] = relationship(
        init=False, default_factory=list, back_populates="match"
    )
