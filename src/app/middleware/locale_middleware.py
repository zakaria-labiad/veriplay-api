from __future__ import annotations

from collections.abc import Awaitable, Callable

from app.i18n.locale import get_locale_from_headers
from fastapi import Request, Response


class LocaleMiddleware:
    def __init__(self, app: Callable[[Request], Awaitable[Response]]) -> None:
        self.app = app

    async def __call__(self, scope: dict, receive: Callable, send: Callable) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)
        request.state.locale = get_locale_from_headers(request.headers)
        await self.app(scope, receive, send)
