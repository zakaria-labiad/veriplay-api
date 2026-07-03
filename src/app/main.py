from app.api.v0.analytics.analytics_route import router as analytics_router
from app.api.v0.attendance.attendance_route import router as attendance_router
from app.api.v0.auth.auth_route import router as auth_router
from app.api.v0.matches.matches_route import router as matches_router
from app.api.v0.media.media_route import router as media_router
from app.api.v0.users.users_route import router as users_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.i18n.dependencies import get_locale
from app.i18n.translator import translate, translate_validation_error
from app.middleware.locale_middleware import LocaleMiddleware
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    app = FastAPI(title=settings.app_name)
    app.add_middleware(LocaleMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(auth_router, prefix=settings.api_prefix)
    app.include_router(analytics_router, prefix=settings.api_prefix)
    app.include_router(users_router, prefix=settings.api_prefix)
    app.include_router(matches_router, prefix=settings.api_prefix)
    app.include_router(attendance_router, prefix=settings.api_prefix)
    app.include_router(media_router, prefix=settings.api_prefix)

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        locale = get_locale(request)
        detail = translate(exc.detail, locale) if isinstance(exc.detail, str) else exc.detail
        return JSONResponse(
            status_code=exc.status_code, content={"detail": detail}, headers=exc.headers
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        locale = get_locale(request)
        return JSONResponse(
            status_code=422,
            content={
                "detail": [translate_validation_error(error, locale) for error in exc.errors()]
            },
        )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
