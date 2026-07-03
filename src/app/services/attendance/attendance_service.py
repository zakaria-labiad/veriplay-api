from datetime import UTC, datetime

from app.common.enums import Checkpoint
from app.common.geo import calculate_distance_meters
from app.core.qr_tokens import is_qr_token_active
from app.core.security import decode_token
from app.exceptions.http_exceptions import conflict, not_found, unauthorized
from app.mappers.attendance.attendance_mapper import attendance_mapper
from app.models.attendance.attendance_records import AttendanceRecord
from app.models.auth.users import User
from app.repos.attendance.attendance_repo import attendance_repo
from app.repos.matches.matches_repo import matches_repo
from app.schemas.attendance.attendance_dto import (
    AttendanceConfirmDto,
    AttendanceResponseDto,
    AttendanceReviewDto,
    AttendanceSummaryDto,
    AttendanceVoidDto,
)
from app.services.media.media_service import media_service
from app.validators.attendance.attendance_validator import attendance_validator
from app.validators.matches.matches_validator import matches_validator
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession


class AttendanceService:
    async def list_attendance(
        self,
        session: AsyncSession,
        *,
        reviewed_by_user_id: int | None = None,
    ) -> list[AttendanceResponseDto]:
        records = await attendance_repo.list_all(
            session,
            reviewed_by_user_id=reviewed_by_user_id,
        )
        media_by_record_id = await media_service.list_attendance_photos(
            session, [record.id for record in records]
        )
        return [
            attendance_mapper.to_response(record, media_by_record_id.get(record.id))
            for record in records
        ]

    async def list_match_attendance(
        self, session: AsyncSession, match_id: int
    ) -> list[AttendanceSummaryDto]:
        match = await matches_repo.get_by_id(session, match_id)
        if match is None:
            raise not_found("Match not found")
        records = await attendance_repo.list_for_match(session, match_id)
        media_by_record_id = await media_service.list_attendance_photos(
            session, [record.id for record in records]
        )
        return [
            attendance_mapper.to_summary(
                match_player,
                [record for record in records if record.player_id == match_player.player_id],
                media_by_record_id,
            )
            for match_player in match.players
            if match_player.removed_at is None and match_player.player.deleted_at is None
        ]

    async def confirm(
        self,
        session: AsyncSession,
        player: User,
        payload: AttendanceConfirmDto,
        photo: UploadFile,
    ) -> AttendanceResponseDto:
        try:
            decoded = decode_token(payload.qr_token, "attendance_qr")
            match_id = int(str(decoded["sub"]))
            checkpoint = Checkpoint(str(decoded["checkpoint"]))
        except (KeyError, TypeError, ValueError) as exc:
            raise unauthorized("Invalid or expired QR token") from exc
        if not is_qr_token_active(
            payload.qr_token,
            match_id=match_id,
            checkpoint=checkpoint,
        ):
            raise unauthorized("Invalid or expired QR token")

        match = await matches_repo.get_by_id(session, match_id)
        if match is None:
            raise not_found("Match not found")
        if await attendance_repo.get_for_player_checkpoint(
            session, match_id=match.id, player_id=player.id, checkpoint=checkpoint
        ):
            raise conflict("Attendance was already confirmed for this checkpoint")

        belongs_to_match = await matches_repo.player_belongs_to_match(
            session, match_id=match.id, player_id=player.id
        )
        distance = calculate_distance_meters(
            match.latitude,
            match.longitude,
            payload.latitude,
            payload.longitude,
        )
        status, reason = attendance_validator.status_for_validation(
            belongs_to_match=belongs_to_match,
            qr_valid=True,
            inside_window=matches_validator.is_inside_checkpoint_window(
                match,
                checkpoint,
                datetime.now(UTC),
            ),
            inside_radius=distance <= match.zone_radius_meters,
            has_photo=bool(photo.filename),
        )
        record = AttendanceRecord(
            match_id=match.id,
            player_id=player.id,
            checkpoint=checkpoint,
            latitude=payload.latitude,
            longitude=payload.longitude,
            calculated_distance=round(distance, 2),
            validation_status=status,
            rejection_reason=reason,
        )
        created = await attendance_repo.create(session, record)
        media = await media_service.store_attendance_photo(
            session,
            attendance_id=created.id,
            uploader_id=player.id,
            upload=photo,
        )
        await session.commit()
        return attendance_mapper.to_response(created, media)

    async def review(
        self,
        session: AsyncSession,
        attendance_id: int,
        payload: AttendanceReviewDto,
        reviewer: User,
    ) -> AttendanceResponseDto:
        record = await attendance_repo.get_by_id(session, attendance_id)
        if record is None:
            raise not_found("Attendance record not found")
        if record.voided_at is not None:
            raise conflict("Voided attendance cannot be reviewed")
        record.review_status = payload.review_status
        record.review_note = (
            payload.review_note.strip() if payload.review_note else None
        )
        record.reviewed_by_user_id = reviewer.id
        record.reviewed_at = datetime.now(UTC)
        await session.commit()
        media = await media_service.list_attendance_photos(session, [record.id])
        return attendance_mapper.to_response(record, media.get(record.id))

    async def void(
        self,
        session: AsyncSession,
        attendance_id: int,
        payload: AttendanceVoidDto,
        reviewer: User,
    ) -> AttendanceResponseDto:
        record = await attendance_repo.get_by_id(session, attendance_id)
        if record is None:
            raise not_found("Attendance record not found")
        if record.voided_at is not None:
            raise conflict("Attendance record is already voided")
        record.voided_at = datetime.now(UTC)
        record.voided_by_user_id = reviewer.id
        record.void_reason = payload.reason.strip()
        await session.commit()
        media = await media_service.list_attendance_photos(session, [record.id])
        return attendance_mapper.to_response(record, media.get(record.id))


attendance_service = AttendanceService()
