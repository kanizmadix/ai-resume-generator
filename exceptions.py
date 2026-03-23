"""
Custom exception classes and FastAPI exception handlers.
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Base class for application errors."""

    status_code: int = 500
    code: str = "app_error"

    def __init__(self, message: str = "", *, status_code: int | None = None):
        super().__init__(message)
        self.message = message or self.__class__.__name__
        if status_code is not None:
            self.status_code = status_code


class ResumeGenerationError(AppError):
    status_code = 502
    code = "resume_generation_error"


class ATSScoreError(AppError):
    status_code = 502
    code = "ats_score_error"


class StorageError(AppError):
    status_code = 500
    code = "storage_error"


class RateLimitExceeded(AppError):
    status_code = 429
    code = "rate_limit_exceeded"


# ─────────────────────────────────────────────────────────────────────────────
# FastAPI exception handlers
# ─────────────────────────────────────────────────────────────────────────────
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": exc.code,
                "message": exc.message,
                "path": request.url.path,
            },
        },
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "internal_error",
                "message": str(exc) or "Internal server error",
                "path": request.url.path,
            },
        },
    )


def register_exception_handlers(app) -> None:
    """Wire exception handlers onto a FastAPI app."""
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)
