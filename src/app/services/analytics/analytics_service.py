from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime

from app.common.enums import AttendanceStatus, Checkpoint, MatchStatus, ReviewStatus, RoleName
from app.common.time import MATCH_TIMEZONE, combine_match_datetime, match_status_for
from app.models.attendance.attendance_records import AttendanceRecord
from app.models.matches.match_players import MatchPlayer
from app.models.matches.matches import Match
from app.repos.analytics.analytics_repo import analytics_repo
from app.schemas.analytics.analytics_dto import (
    AdminDashboardResponseDto,
    AnalyticsDateRangeDto,
    AnalyticsPeriodDto,
    CheckpointCompletionDto,
    ClubSnapshotDto,
    DashboardSummaryDto,
    MatchCompletionDto,
    PlayerAttentionDto,
    ReviewBreakdownDto,
    ReviewQueueItemDto,
    UpcomingMatchDto,
    ValidationTrendDto,
)
from sqlalchemy.ext.asyncio import AsyncSession

CHECKPOINTS = (Checkpoint.START, Checkpoint.MIDDLE, Checkpoint.END)


@dataclass
class PlayerPeriodStats:
    player_id: int
    player_name: str
    expected: int = 0
    submitted: int = 0
    concerns: int = 0
    pending: int = 0
    last_attendance_at: datetime | None = None


class AnalyticsService:
    async def get_admin_dashboard(
        self,
        session: AsyncSession,
        filters: AnalyticsDateRangeDto,
        *,
        now: datetime | None = None,
    ) -> AdminDashboardResponseDto:
        generated_at = now or datetime.now(UTC)
        if generated_at.tzinfo is None:
            generated_at = generated_at.replace(tzinfo=UTC)
        local_today = generated_at.astimezone(MATCH_TIMEZONE).date()

        period_matches = await analytics_repo.list_period_matches(
            session,
            date_from=filters.date_from,
            date_to=filters.date_to,
        )
        operational_matches = await analytics_repo.list_operational_matches(
            session,
            date_from=local_today,
        )
        pending_counts = await analytics_repo.get_pending_review_counts(session)
        review_queue = await analytics_repo.list_review_queue(session, limit=6)
        active_users = await analytics_repo.count_active_users_by_role(session)

        played_matches = [
            match
            for match in period_matches
            if match_status_for(
                match.date,
                match.start_time,
                match.end_time,
                generated_at,
            )
            == MatchStatus.PLAYED
        ]
        active_period_records = [
            record
            for match in period_matches
            for record in match.attendance_records
            if record.voided_at is None
        ]
        match_completion, checkpoint_completion, player_attention = self._completion_metrics(
            played_matches
        )
        expected_checkpoints = sum(item.expected for item in checkpoint_completion)
        submitted_checkpoints = sum(item.completed for item in checkpoint_completion)
        evidence_concerns = sum(
            record.validation_status in {AttendanceStatus.SUSPICIOUS, AttendanceStatus.REJECTED}
            for record in active_period_records
        )
        upcoming_matches = self._upcoming_matches(operational_matches, generated_at)
        matches_needing_setup = sum(bool(item.readiness_issues) for item in upcoming_matches)

        return AdminDashboardResponseDto(
            generated_at=generated_at,
            period=AnalyticsPeriodDto(
                date_from=filters.date_from,
                date_to=filters.date_to,
            ),
            summary=DashboardSummaryDto(
                played_matches=len(played_matches),
                expected_checkpoints=expected_checkpoints,
                submitted_checkpoints=submitted_checkpoints,
                attendance_completion_rate=self._percentage(
                    submitted_checkpoints,
                    expected_checkpoints,
                ),
                evidence_concerns=evidence_concerns,
                evidence_concern_rate=self._percentage(
                    evidence_concerns,
                    len(active_period_records),
                ),
                pending_reviews=pending_counts.total,
                urgent_reviews=pending_counts.urgent,
                matches_needing_setup=matches_needing_setup,
            ),
            club_snapshot=ClubSnapshotDto(
                active_players=active_users.get(RoleName.PLAYER.value, 0),
                active_managers=active_users.get(RoleName.MANAGER.value, 0),
            ),
            match_completion=match_completion,
            validation_trend=self._validation_trend(active_period_records),
            checkpoint_completion=checkpoint_completion,
            review_breakdown=self._review_breakdown(active_period_records),
            review_queue=[self._review_queue_item(record) for record in review_queue],
            upcoming_matches=upcoming_matches[:5],
            players_needing_attention=player_attention[:8],
        )

    def _completion_metrics(
        self,
        matches: list[Match],
    ) -> tuple[
        list[MatchCompletionDto],
        list[CheckpointCompletionDto],
        list[PlayerAttentionDto],
    ]:
        checkpoint_expected = {checkpoint: 0 for checkpoint in CHECKPOINTS}
        checkpoint_completed = {checkpoint: 0 for checkpoint in CHECKPOINTS}
        player_stats: dict[int, PlayerPeriodStats] = {}
        completion_rows: list[MatchCompletionDto] = []

        for match in matches:
            assignments = self._expected_assignments(match)
            expected_player_ids = {assignment.player_id for assignment in assignments}
            records = [
                record
                for record in match.attendance_records
                if record.voided_at is None and record.player_id in expected_player_ids
            ]
            completed_by_checkpoint = {
                checkpoint: sum(record.checkpoint == checkpoint for record in records)
                for checkpoint in CHECKPOINTS
            }
            assigned_players = len(assignments)
            for checkpoint in CHECKPOINTS:
                checkpoint_expected[checkpoint] += assigned_players
                checkpoint_completed[checkpoint] += completed_by_checkpoint[checkpoint]

            completion_rows.append(
                MatchCompletionDto(
                    match_id=match.id,
                    opponent=match.opponent,
                    date=match.date,
                    manager_name=match.manager.full_name if match.manager else None,
                    assigned_players=assigned_players,
                    start_completed=completed_by_checkpoint[Checkpoint.START],
                    middle_completed=completed_by_checkpoint[Checkpoint.MIDDLE],
                    end_completed=completed_by_checkpoint[Checkpoint.END],
                    start_rate=self._percentage(
                        completed_by_checkpoint[Checkpoint.START],
                        assigned_players,
                    ),
                    middle_rate=self._percentage(
                        completed_by_checkpoint[Checkpoint.MIDDLE],
                        assigned_players,
                    ),
                    end_rate=self._percentage(
                        completed_by_checkpoint[Checkpoint.END],
                        assigned_players,
                    ),
                    overall_rate=self._percentage(
                        len(records),
                        assigned_players * len(CHECKPOINTS),
                    ),
                )
            )
            self._update_player_stats(player_stats, assignments, records)

        completion_rows = sorted(
            completion_rows,
            key=lambda item: (item.date, item.match_id),
        )[-12:]
        checkpoint_rows = [
            CheckpointCompletionDto(
                checkpoint=checkpoint,
                expected=checkpoint_expected[checkpoint],
                completed=checkpoint_completed[checkpoint],
                missing=max(
                    checkpoint_expected[checkpoint] - checkpoint_completed[checkpoint],
                    0,
                ),
                completion_rate=self._percentage(
                    checkpoint_completed[checkpoint],
                    checkpoint_expected[checkpoint],
                ),
            )
            for checkpoint in CHECKPOINTS
        ]
        player_rows = sorted(
            (
                PlayerAttentionDto(
                    player_id=stats.player_id,
                    player_name=stats.player_name,
                    expected_checkpoints=stats.expected,
                    submitted_checkpoints=stats.submitted,
                    completion_rate=self._percentage(stats.submitted, stats.expected),
                    evidence_concerns=stats.concerns,
                    pending_reviews=stats.pending,
                    last_attendance_at=stats.last_attendance_at,
                )
                for stats in player_stats.values()
                if stats.expected > 0
            ),
            key=lambda item: (
                item.completion_rate,
                -item.evidence_concerns,
                item.player_name.lower(),
            ),
        )
        return completion_rows, checkpoint_rows, player_rows

    def _update_player_stats(
        self,
        player_stats: dict[int, PlayerPeriodStats],
        assignments: list[MatchPlayer],
        records: list[AttendanceRecord],
    ) -> None:
        records_by_player: dict[int, list[AttendanceRecord]] = defaultdict(list)
        for record in records:
            records_by_player[record.player_id].append(record)

        for assignment in assignments:
            player = assignment.player
            if player.deleted_at is not None or not player.is_active:
                continue
            stats = player_stats.setdefault(
                player.id,
                PlayerPeriodStats(
                    player_id=player.id,
                    player_name=player.full_name,
                ),
            )
            stats.expected += len(CHECKPOINTS)
            player_records = records_by_player[player.id]
            stats.submitted += len(player_records)
            stats.concerns += sum(
                record.validation_status
                in {AttendanceStatus.SUSPICIOUS, AttendanceStatus.REJECTED}
                for record in player_records
            )
            stats.pending += sum(
                record.review_status == ReviewStatus.PENDING for record in player_records
            )
            record_timestamps = [record.timestamp for record in player_records]
            if record_timestamps:
                latest = max(record_timestamps)
                if stats.last_attendance_at is None or latest > stats.last_attendance_at:
                    stats.last_attendance_at = latest

    def _expected_assignments(self, match: Match) -> list[MatchPlayer]:
        match_end = combine_match_datetime(match.date, match.end_time)
        return [
            assignment
            for assignment in match.players
            if assignment.removed_at is None
            or self._as_utc(assignment.removed_at) > match_end
        ]

    def _validation_trend(
        self,
        records: list[AttendanceRecord],
    ) -> list[ValidationTrendDto]:
        by_date: dict[date, dict[AttendanceStatus, int]] = defaultdict(
            lambda: {status: 0 for status in AttendanceStatus}
        )
        for record in records:
            by_date[record.match.date][record.validation_status] += 1
        return [
            ValidationTrendDto(
                date=match_date,
                valid=counts[AttendanceStatus.VALID],
                suspicious=counts[AttendanceStatus.SUSPICIOUS],
                rejected=counts[AttendanceStatus.REJECTED],
            )
            for match_date, counts in sorted(by_date.items())
        ]

    def _review_breakdown(
        self,
        records: list[AttendanceRecord],
    ) -> list[ReviewBreakdownDto]:
        counts = {
            status: sum(record.review_status == status for record in records)
            for status in ReviewStatus
        }
        return [
            ReviewBreakdownDto(
                status=status,
                count=counts[status],
                percentage=self._percentage(counts[status], len(records)),
            )
            for status in (
                ReviewStatus.PENDING,
                ReviewStatus.APPROVED,
                ReviewStatus.REJECTED,
            )
        ]

    def _upcoming_matches(
        self,
        matches: list[Match],
        now: datetime,
    ) -> list[UpcomingMatchDto]:
        upcoming: list[UpcomingMatchDto] = []
        for match in matches:
            status = match_status_for(match.date, match.start_time, match.end_time, now)
            if status == MatchStatus.PLAYED:
                continue
            manager = match.manager
            issues: list[str] = []
            if manager is None:
                issues.append("missing_manager")
            elif manager.deleted_at is not None or not manager.is_active:
                issues.append("inactive_manager")
            active_players = sum(
                assignment.removed_at is None
                and assignment.player.deleted_at is None
                and assignment.player.is_active
                for assignment in match.players
            )
            if active_players == 0:
                issues.append("no_active_players")
            upcoming.append(
                UpcomingMatchDto(
                    match_id=match.id,
                    opponent=match.opponent,
                    date=match.date,
                    start_time=match.start_time.isoformat(timespec="minutes"),
                    end_time=match.end_time.isoformat(timespec="minutes"),
                    status=status,
                    manager_id=manager.id if manager else None,
                    manager_name=manager.full_name if manager else None,
                    active_players=active_players,
                    readiness_issues=issues,
                )
            )
        return upcoming

    def _review_queue_item(
        self,
        record: AttendanceRecord,
    ) -> ReviewQueueItemDto:
        return ReviewQueueItemDto(
            attendance_id=record.id,
            player_id=record.player_id,
            player_name=record.player.full_name,
            match_id=record.match_id,
            opponent=record.match.opponent,
            checkpoint=record.checkpoint,
            validation_status=record.validation_status,
            timestamp=record.timestamp,
            calculated_distance=record.calculated_distance,
        )

    def _percentage(self, numerator: int, denominator: int) -> float:
        if denominator <= 0:
            return 0.0
        return round((numerator / denominator) * 100, 1)

    def _as_utc(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


analytics_service = AnalyticsService()
