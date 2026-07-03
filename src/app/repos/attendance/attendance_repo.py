from app.common.enums import Checkpoint
from app.models.attendance.attendance_records import AttendanceRecord
from app.models.auth.users import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


class AttendanceRepo:
    async def list_all(
        self,
        session: AsyncSession,
        *,
        reviewed_by_user_id: int | None = None,
    ) -> list[AttendanceRecord]:
        query = (
            select(AttendanceRecord)
            .options(
                selectinload(AttendanceRecord.match),
                selectinload(AttendanceRecord.player).selectinload(User.role),
            )
            .where(AttendanceRecord.voided_at.is_(None))
        )
        if reviewed_by_user_id is not None:
            query = query.where(
                AttendanceRecord.reviewed_by_user_id == reviewed_by_user_id
            )
        result = await session.execute(
            query.order_by(AttendanceRecord.reviewed_at.desc())
        )
        return list(result.scalars().all())

    async def list_for_match(self, session: AsyncSession, match_id: int) -> list[AttendanceRecord]:
        result = await session.execute(
            select(AttendanceRecord)
            .options(
                selectinload(AttendanceRecord.match),
                selectinload(AttendanceRecord.player).selectinload(User.role),
            )
            .where(
                AttendanceRecord.match_id == match_id,
                AttendanceRecord.voided_at.is_(None),
            )
            .order_by(AttendanceRecord.timestamp.desc())
        )
        return list(result.scalars().all())

    async def get_by_id(self, session: AsyncSession, attendance_id: int) -> AttendanceRecord | None:
        result = await session.execute(
            select(AttendanceRecord)
            .options(
                selectinload(AttendanceRecord.match),
                selectinload(AttendanceRecord.player).selectinload(User.role),
            )
            .where(AttendanceRecord.id == attendance_id)
        )
        return result.scalar_one_or_none()

    async def get_for_player_checkpoint(
        self,
        session: AsyncSession,
        *,
        match_id: int,
        player_id: int,
        checkpoint: Checkpoint,
    ) -> AttendanceRecord | None:
        result = await session.execute(
            select(AttendanceRecord).where(
                AttendanceRecord.match_id == match_id,
                AttendanceRecord.player_id == player_id,
                AttendanceRecord.checkpoint == checkpoint,
                AttendanceRecord.voided_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def create(self, session: AsyncSession, record: AttendanceRecord) -> AttendanceRecord:
        session.add(record)
        await session.flush()
        created = await session.scalar(
            select(AttendanceRecord)
            .options(
                selectinload(AttendanceRecord.match),
                selectinload(AttendanceRecord.player).selectinload(User.role),
            )
            .where(AttendanceRecord.id == record.id)
        )
        if created is None:
            raise RuntimeError("Attendance record was not persisted")
        return created


attendance_repo = AttendanceRepo()
