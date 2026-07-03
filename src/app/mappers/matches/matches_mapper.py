from app.common.time import match_midpoint_offset_minutes, match_status_for
from app.mappers.users.users_mapper import users_mapper
from app.models.matches.matches import Match
from app.schemas.matches.matches_dto import AttendanceWindowDto, MatchResponseDto, MatchWindowsDto


class MatchMapper:
    def to_windows(self, match: Match) -> MatchWindowsDto:
        buffer = match.attendance_buffer_minutes
        midpoint = match_midpoint_offset_minutes(match.start_time, match.end_time)
        return MatchWindowsDto(
            start=AttendanceWindowDto(
                opens=-buffer,
                closes=buffer,
            ),
            middle=AttendanceWindowDto(
                opens=midpoint - buffer,
                closes=midpoint + buffer,
            ),
            end=AttendanceWindowDto(
                opens=-buffer,
                closes=buffer,
            ),
        )

    def to_response(self, match: Match) -> MatchResponseDto:
        return MatchResponseDto(
            id=match.id,
            opponent=match.opponent,
            status=match_status_for(match.date, match.start_time, match.end_time),
            date=match.date,
            start_time=match.start_time,
            end_time=match.end_time,
            latitude=match.latitude,
            longitude=match.longitude,
            zone_radius_meters=match.zone_radius_meters,
            attendance_buffer_minutes=match.attendance_buffer_minutes,
            manager=(
                users_mapper.to_response(match.manager)
                if match.manager and match.manager.deleted_at is None
                else None
            ),
            players=[
                users_mapper.to_response(player.player)
                for player in match.players
                if player.removed_at is None and player.player.deleted_at is None
            ],
            windows=self.to_windows(match),
            created_at=match.created_at,
        )


matches_mapper = MatchMapper()
