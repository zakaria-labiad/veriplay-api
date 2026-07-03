import base64
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path

from app.common.enums import AttendanceStatus, Checkpoint, MatchStatus, ReviewStatus
from app.common.time import combine_match_datetime, match_status_for
from app.core.config import get_settings
from app.models.attendance.attendance_records import AttendanceRecord
from app.models.auth.users import User
from app.models.matches.match_players import MatchPlayer
from app.models.matches.matches import Match
from app.models.media.media import Media
from app.repos.media.media_repo import media_repo
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

CHECKPOINTS = [Checkpoint.START, Checkpoint.MIDDLE, Checkpoint.END]
ATTENDANCE_MODEL_TYPE = "attendance_record"
ATTENDANCE_COLLECTION = "attendance_photo"
SEED_PHOTO_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUB"
    "AScY42YAAAAASUVORK5CYII="
)


async def seed_attendance(session: AsyncSession, matches: list[Match], admin: User) -> None:
    now = datetime.now(UTC)
    await _seed_voided_correction(session, matches, admin, now)

    for match_index, match in enumerate(matches):
        status = match_status_for(match.date, match.start_time, match.end_time, now)
        if status == MatchStatus.NOT_YET:
            continue

        assigned_players = [
            match_player
            for match_player in match.players
            if match_player.removed_at is None and match_player.player.is_active
        ]
        player_limit = min(len(assigned_players), 10 + (match_index % 8))
        for player_index, match_player in enumerate(assigned_players[:player_limit]):
            for checkpoint_index, checkpoint in enumerate(CHECKPOINTS):
                timestamp = _checkpoint_timestamp(match, checkpoint) + timedelta(
                    minutes=player_index % 7
                )
                if timestamp > now:
                    continue
                if await _active_attendance_exists(
                    session, match.id, match_player.player_id, checkpoint
                ):
                    continue

                record = _build_attendance_record(
                    match,
                    match_player,
                    checkpoint,
                    player_index,
                    timestamp,
                )
                _apply_review(
                    record,
                    admin,
                    decision_index=match_index + player_index + checkpoint_index,
                    now=now,
                )
                session.add(record)
                await session.flush()
                await _ensure_attendance_media(session, record)


def _build_attendance_record(
    match: Match,
    match_player: MatchPlayer,
    checkpoint: Checkpoint,
    player_index: int,
    timestamp: datetime,
) -> AttendanceRecord:
    distance = float(12 + ((player_index * 17) % max(match.zone_radius_meters + 80, 100)))
    inside_radius = distance <= match.zone_radius_meters
    status = _attendance_status(player_index, inside_radius)

    return AttendanceRecord(
        match_id=match.id,
        player_id=match_player.player_id,
        checkpoint=checkpoint,
        latitude=round(match.latitude + (player_index % 5) * 0.0003, 6),
        longitude=round(match.longitude - (player_index % 5) * 0.0003, 6),
        calculated_distance=round(distance, 2),
        validation_status=status,
        timestamp=timestamp,
        rejection_reason=_rejection_reason(status, inside_radius),
    )


def _apply_review(
    record: AttendanceRecord,
    admin: User,
    *,
    decision_index: int,
    now: datetime,
) -> None:
    decision = decision_index % 3
    if decision == 0:
        return

    record.reviewed_by_user_id = admin.id
    record.reviewed_at = min(record.timestamp + timedelta(minutes=30), now)
    if decision == 1:
        record.review_status = ReviewStatus.APPROVED
        record.review_note = "Position GPS et photo vérifiées par l'administration."
    else:
        record.review_status = ReviewStatus.REJECTED
        record.review_note = "Photo insuffisamment claire pour confirmer la présence."


def _attendance_status(player_index: int, inside_radius: bool) -> AttendanceStatus:
    if not inside_radius:
        return AttendanceStatus.REJECTED
    if player_index % 7 == 0:
        return AttendanceStatus.SUSPICIOUS
    return AttendanceStatus.VALID


def _rejection_reason(status: AttendanceStatus, inside_radius: bool) -> str | None:
    if status == AttendanceStatus.REJECTED and not inside_radius:
        return "Position GPS en dehors de la zone autorisée"
    if status == AttendanceStatus.SUSPICIOUS:
        return "Confirmation nécessitant une vérification administrative"
    return None


def _checkpoint_timestamp(match: Match, checkpoint: Checkpoint) -> datetime:
    start_at = combine_match_datetime(match.date, match.start_time)
    if checkpoint == Checkpoint.START:
        return start_at + timedelta(minutes=2)
    if checkpoint == Checkpoint.MIDDLE:
        return start_at + timedelta(minutes=45)
    return combine_match_datetime(match.date, match.end_time) - timedelta(minutes=4)


async def _active_attendance_exists(
    session: AsyncSession, match_id: int, player_id: int, checkpoint: Checkpoint
) -> bool:
    result = await session.execute(
        select(AttendanceRecord).where(
            AttendanceRecord.match_id == match_id,
            AttendanceRecord.player_id == player_id,
            AttendanceRecord.checkpoint == checkpoint,
            AttendanceRecord.voided_at.is_(None),
        )
    )
    return result.scalar_one_or_none() is not None


async def _ensure_attendance_media(session: AsyncSession, record: AttendanceRecord) -> None:
    existing = await media_repo.list_for_models(
        session,
        model_type=ATTENDANCE_MODEL_TYPE,
        model_ids=[record.id],
        collection_name=ATTENDANCE_COLLECTION,
    )
    if existing:
        return

    stored_file_name = f"seed-confirmation-{record.id}.png"
    relative_path = Path(ATTENDANCE_MODEL_TYPE) / str(record.id) / stored_file_name
    destination = get_settings().upload_dir / relative_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(SEED_PHOTO_BYTES)

    await media_repo.create(
        session,
        Media(
            model_type=ATTENDANCE_MODEL_TYPE,
            model_id=record.id,
            collection_name=ATTENDANCE_COLLECTION,
            original_file_name=f"confirmation-match-{record.match_id}.png",
            stored_file_name=stored_file_name,
            relative_path=relative_path.as_posix(),
            mime_type="image/png",
            size_bytes=len(SEED_PHOTO_BYTES),
            sha256=sha256(SEED_PHOTO_BYTES).hexdigest(),
            order_column=0,
            uploaded_by_user_id=record.player_id,
        ),
    )


async def _seed_voided_correction(
    session: AsyncSession,
    matches: list[Match],
    admin: User,
    now: datetime,
) -> None:
    played_match = next(
        (
            match
            for match in matches
            if match_status_for(match.date, match.start_time, match.end_time, now)
            == MatchStatus.PLAYED
        ),
        None,
    )
    if played_match is None:
        return

    match_player = next(
        (
            item
            for item in played_match.players
            if item.removed_at is None and item.player.is_active
        ),
        None,
    )
    if match_player is None or await _voided_attendance_exists(
        session, played_match.id, match_player.player_id, Checkpoint.START
    ):
        return

    timestamp = _checkpoint_timestamp(played_match, Checkpoint.START)
    record = _build_attendance_record(
        played_match,
        match_player,
        Checkpoint.START,
        player_index=0,
        timestamp=timestamp,
    )
    record.review_status = ReviewStatus.APPROVED
    record.review_note = "Première preuve validée avant correction."
    record.reviewed_by_user_id = admin.id
    record.reviewed_at = timestamp + timedelta(minutes=20)
    record.voided_at = timestamp + timedelta(minutes=30)
    record.voided_by_user_id = admin.id
    record.void_reason = "Preuve annulée après réception d'une photo corrigée."
    session.add(record)
    await session.flush()
    await _ensure_attendance_media(session, record)


async def _voided_attendance_exists(
    session: AsyncSession, match_id: int, player_id: int, checkpoint: Checkpoint
) -> bool:
    result = await session.execute(
        select(AttendanceRecord).where(
            AttendanceRecord.match_id == match_id,
            AttendanceRecord.player_id == player_id,
            AttendanceRecord.checkpoint == checkpoint,
            AttendanceRecord.voided_at.is_not(None),
        )
    )
    return result.scalar_one_or_none() is not None
