from __future__ import annotations

from collections.abc import Callable

from app.i18n.config import DEFAULT_LOCALE
from app.i18n.translator import translate
from fastapi import Request


def get_locale(request: Request) -> str:
    return getattr(request.state, "locale", DEFAULT_LOCALE)


def get_translator(request: Request) -> Callable[[str, dict[str, object] | None], str]:
    locale = get_locale(request)

    def t(key: str, params: dict[str, object] | None = None) -> str:
        return translate(key, locale, params)

    return t
