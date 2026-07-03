import pytest
from app.common.enums import ReviewStatus
from app.schemas.attendance.attendance_dto import AttendanceReviewDto
from pydantic import ValidationError


def test_rejected_review_requires_note() -> None:
    with pytest.raises(ValidationError, match="review note is required"):
        AttendanceReviewDto(
            review_status=ReviewStatus.REJECTED,
            review_note="   ",
        )


def test_pending_is_not_an_admin_decision() -> None:
    with pytest.raises(ValidationError, match="Approved or Rejected"):
        AttendanceReviewDto(review_status=ReviewStatus.PENDING)


def test_approved_review_allows_optional_note() -> None:
    payload = AttendanceReviewDto(
        review_status=ReviewStatus.APPROVED,
        review_note=None,
    )

    assert payload.review_status == ReviewStatus.APPROVED
