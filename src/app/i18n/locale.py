from __future__ import annotations

from collections.abc import Mapping

from app.i18n.config import DEFAULT_LOCALE, RTL_LOCALES, SUPPORTED_LOCALES


def is_supported_locale(locale: str) -> bool:
    return locale in SUPPORTED_LOCALES


def normalize_locale(locale: str | None) -> str:
    if not locale:
        return DEFAULT_LOCALE

    normalized = _primary_locale(locale)
    return normalized if is_supported_locale(normalized) else DEFAULT_LOCALE


def get_locale_from_headers(headers: Mapping[str, str]) -> str:
    x_locale = headers.get("X-Locale") or headers.get("x-locale")
    if x_locale:
        normalized_x_locale = _primary_locale(x_locale)
        if is_supported_locale(normalized_x_locale):
            return normalized_x_locale

    accept_language = headers.get("Accept-Language") or headers.get("accept-language")
    if accept_language:
        return normalize_locale(accept_language)

    return DEFAULT_LOCALE


def get_text_direction(locale: str) -> str:
    return "rtl" if normalize_locale(locale) in RTL_LOCALES else "ltr"


def _primary_locale(locale: str) -> str:
    return locale.lower().split(",", 1)[0].split(";", 1)[0].split("-", 1)[0].split("_", 1)[0]
