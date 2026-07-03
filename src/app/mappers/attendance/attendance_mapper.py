from app.common.enums import Checkpoint
from app.mappers.media.media_mapper import media_mapper
from app.mappers.users.users_mapper import users_mapper
from app.models.attendance.attendance_records import AttendanceRecord
from app.models.matches.match_players import MatchPlayer
from app.models.media.media import Media
from app.schemas.attendance.attendance_dto import (
    AttendanceResponseDto,
    AttendanceSummaryDto,
    PlayerAttendanceDto,
)


class AttendanceMapper:
    def to_response(
        self, record: AttendanceRecord, media: Media | None = None
    ) -> AttendanceResponseDto:
        return AttendanceResponseDto(
            id=record.id,
            match_id=record.match_id,
            match_opponent=record.match.opponent,
            player=users_mapper.to_response(record.player),
            checkpoint=record.checkpoint,
            media=media_mapper.to_response(media) if media else None,
            latitude=record.latitude,
            longitude=record.longitude,
            calculated_distance=record.calculated_distance,
            timestamp=record.timestamp,
            validation_status=record.validation_status,
            rejection_reason=record.rejection_reason,
            review_status=record.review_status,
            review_note=record.review_note,
            reviewed_at=record.reviewed_at,
            voided_at=record.voided_at,
            void_reason=record.void_reason,
        )

    def to_summary(
        self,
        match_player: MatchPlayer,
        records: list[AttendanceRecord],
        media_by_record_id: dict[int, Media] | None = None,
    ) -> AttendanceSummaryDto:
        by_checkpoint = {record.checkpoint: record for record in records}
        return AttendanceSummaryDto(
            player=users_mapper.to_response(match_player.player),
            start=self._maybe_response(by_checkpoint.get(Checkpoint.START), media_by_record_id),
            middle=self._maybe_response(by_checkpoint.get(Checkpoint.MIDDLE), media_by_record_id),
            end=self._maybe_response(by_checkpoint.get(Checkpoint.END), media_by_record_id),
        )

    def to_player_attendance(
        self,
        records: list[AttendanceRecord],
        media_by_record_id: dict[int, Media] | None = None,
    ) -> PlayerAttendanceDto:
        by_checkpoint = {record.checkpoint: record for record in records}
        return PlayerAttendanceDto(
            start=self._maybe_response(by_checkpoint.get(Checkpoint.START), media_by_record_id),
            middle=self._maybe_response(by_checkpoint.get(Checkpoint.MIDDLE), media_by_record_id),
            end=self._maybe_response(by_checkpoint.get(Checkpoint.END), media_by_record_id),
        )

    def _maybe_response(
        self,
        record: AttendanceRecord | None,
        media_by_record_id: dict[int, Media] | None,
    ) -> AttendanceResponseDto | None:
        if record is None:
            return None
        return self.to_response(
            record,
            media_by_record_id.get(record.id) if media_by_record_id else None,
        )


attendance_mapper = AttendanceMapper()
