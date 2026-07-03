from enum import StrEnum


class RoleName(StrEnum):
    ADMIN = "Admin"
    SUB_ADMIN = "SubAdmin"
    MANAGER = "Manager"
    PLAYER = "Player"


class Checkpoint(StrEnum):
    START = "Start"
    MIDDLE = "Middle"
    END = "End"


class MatchStatus(StrEnum):
    NOT_YET = "Not yet"
    IN_PROGRESS = "In progress"
    PLAYED = "Played"


class AttendanceStatus(StrEnum):
    VALID = "Valid"
    SUSPICIOUS = "Suspicious"
    REJECTED = "Rejected"


class ReviewStatus(StrEnum):
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"
