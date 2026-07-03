from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.i18n.config import DEFAULT_LOCALE

MESSAGES_ROOT = Path(__file__).parent / "messages"

LEGACY_MESSAGE_KEYS = {
    "A review note is required when attendance is rejected": (
        "attendance.errors.review_note_required"
    ),
    "A user with this email already exists": "users.errors.email_exists",
    "Assigned manager must have the Manager role": "matches.errors.assigned_manager_role",
    "Attendance photo exceeds the maximum allowed size": "media.errors.photo_too_large",
    "Attendance photo is empty": "media.errors.photo_empty",
    "Attendance photo must be a JPEG, PNG, or WebP image": "media.errors.invalid_photo_type",
    "Attendance record is already voided": "attendance.errors.already_voided",
    "Attendance record not found": "attendance.errors.record_not_found",
    "Attendance was already confirmed for this checkpoint": "attendance.errors.already_confirmed",
    "Authentication required": "auth.errors.authentication_required",
    "Date is required": "matches.errors.date_required",
    "Date must use DD/MM/YYYY or YYYY-MM-DD": "matches.errors.invalid_date_format",
    "Deleted match not found": "matches.errors.deleted_not_found",
    "Deleted user not found": "users.errors.deleted_not_found",
    "Inactive or missing user": "users.errors.inactive_or_missing",
    "Invalid access token": "auth.errors.invalid_access_token",
    "Invalid email or password": "auth.errors.invalid_credentials",
    "Invalid or expired QR token": "attendance.errors.invalid_or_expired_qr",
    "Invalid refresh token": "auth.errors.invalid_refresh_token",
    "Invalid token": "auth.errors.invalid_token",
    "Invalid token type": "auth.errors.invalid_token_type",
    "Match end time must be after start time": "matches.errors.end_before_start",
    "Match not found": "matches.errors.not_found",
    "Media file not found": "media.errors.file_not_found",
    "Media not found": "media.errors.not_found",
    "Media owner not found": "media.errors.owner_not_found",
    "Only Player users can be assigned to a match": "matches.errors.only_players_assignable",
    "Only the assigned manager can generate QR codes for this match": (
        "matches.errors.only_assigned_manager_qr_generate"
    ),
    "Only the assigned manager can revoke QR codes for this match": (
        "matches.errors.only_assigned_manager_qr_revoke"
    ),
    "Permission denied": "auth.errors.permission_denied",
    "Played matches cannot be edited or deleted": "matches.errors.played_match_locked",
    "Player not found": "users.errors.player_not_found",
    "Sub-admins cannot manage administrative accounts": (
        "users.errors.sub_admin_administrative_accounts"
    ),
    "The primary admin account cannot be created": "users.errors.primary_admin_create",
    "The primary admin account cannot be deactivated": (
        "users.errors.primary_admin_deactivate"
    ),
    "The primary admin account cannot be deleted": "users.errors.primary_admin_delete",
    "The primary admin role cannot be changed": "users.errors.primary_admin_role",
    "Review status must be Approved or Rejected": "attendance.errors.invalid_review_status",
    "Unknown role": "users.errors.unknown_role",
    "User not found": "users.errors.not_found",
    "Voided attendance cannot be reviewed": "attendance.errors.voided_cannot_be_reviewed",
    "You cannot access this attendance photo": "media.errors.attendance_photo_forbidden",
    "You cannot access this media": "media.errors.forbidden",
    "You cannot delete your own account": "users.errors.delete_self",
    "field_required": "common.validation.field_required",
    "invalid_value": "common.validation.invalid_value",
}


@lru_cache(maxsize=8)
def load_locale_messages(locale: str) -> dict[str, Any]:
    locale_root = MESSAGES_ROOT / locale
    messages: dict[str, Any] = {}

    if not locale_root.exists():
        return messages

    for domain_path in sorted(path for path in locale_root.iterdir() if path.is_dir()):
        domain_messages: dict[str, Any] = {}
        for file_path in sorted(domain_path.glob("*.json")):
            domain_messages[file_path.stem] = json.loads(file_path.read_text(encoding="utf-8"))
        messages[domain_path.name] = domain_messages

    return messages


def translate(
    key: str, locale: str = DEFAULT_LOCALE, params: dict[str, object] | None = None
) -> str:
    translation_key = LEGACY_MESSAGE_KEYS.get(key, key)
    message = _resolve(load_locale_messages(locale), translation_key)

    if message is None and locale != DEFAULT_LOCALE:
        message = _resolve(load_locale_messages(DEFAULT_LOCALE), translation_key)

    if message is None:
        return _missing_message(translation_key)

    if params:
        return message.format(**params)

    return message


def translate_validation_error(error: dict[str, Any], locale: str) -> dict[str, Any]:
    translated = dict(error)
    message = str(error.get("msg", ""))
    field = _field_name(error.get("loc"))

    if message.lower() in {"field required", "missing"}:
        translated["msg"] = translate("common.validation.field_required", locale, {"field": field})
    elif message.startswith("Value error, "):
        translated["msg"] = translate(message.removeprefix("Value error, "), locale)
    elif message.startswith("Input should be a valid"):
        translated["msg"] = translate("common.validation.invalid_value", locale, {"field": field})
    else:
        translated["msg"] = translate(message, locale)

    return translated


def _resolve(messages: dict[str, Any], key: str) -> str | None:
    value: Any = messages
    for part in key.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(part)

    return value if isinstance(value, str) else None


def _field_name(location: object) -> str:
    if not isinstance(location, list | tuple) or not location:
        return "field"
    return str(location[-1]).replace("_", " ")


def _missing_message(key: str) -> str:
    if os.getenv("ENVIRONMENT", "development") == "development":
        return f"[missing:{key}]"
    return "Request failed"
