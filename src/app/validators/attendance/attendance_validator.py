from app.common.enums import AttendanceStatus


class AttendanceValidator:
    def status_for_validation(
        self,
        *,
        belongs_to_match: bool,
        qr_valid: bool,
        inside_window: bool,
        inside_radius: bool,
        has_photo: bool,
    ) -> tuple[AttendanceStatus, str | None]:
        if not belongs_to_match:
            return AttendanceStatus.REJECTED, "Player is not assigned to this match"
        if not qr_valid:
            return AttendanceStatus.REJECTED, "QR code is invalid or expired"
        if not has_photo:
            return AttendanceStatus.REJECTED, "Camera photo is required"
        if not inside_window:
            return AttendanceStatus.REJECTED, "Confirmation is outside the checkpoint window"
        if not inside_radius:
            return AttendanceStatus.SUSPICIOUS, "GPS location is outside the stadium radius"
        return AttendanceStatus.VALID, None


attendance_validator = AttendanceValidator()
