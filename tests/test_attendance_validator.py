from app.common.enums import AttendanceStatus
from app.validators.attendance.attendance_validator import attendance_validator


def test_attendance_validator_accepts_valid_confirmation() -> None:
    status, reason = attendance_validator.status_for_validation(
        belongs_to_match=True,
        qr_valid=True,
        inside_window=True,
        inside_radius=True,
        has_photo=True,
    )

    assert status == AttendanceStatus.VALID
    assert reason is None


def test_attendance_validator_marks_outside_radius_suspicious() -> None:
    status, reason = attendance_validator.status_for_validation(
        belongs_to_match=True,
        qr_valid=True,
        inside_window=True,
        inside_radius=False,
        has_photo=True,
    )

    assert status == AttendanceStatus.SUSPICIOUS
    assert reason == "GPS location is outside the stadium radius"


def test_attendance_validator_rejects_unassigned_player() -> None:
    status, reason = attendance_validator.status_for_validation(
        belongs_to_match=False,
        qr_valid=True,
        inside_window=True,
        inside_radius=True,
        has_photo=True,
    )

    assert status == AttendanceStatus.REJECTED
    assert reason == "Player is not assigned to this match"
