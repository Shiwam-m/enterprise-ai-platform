from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.logger import get_logger

logger = get_logger(__name__)


class AppBaseError(Exception):
    """Base domain exception mapped to structured JSON HTTP responses."""

    def __init__(self, message: str, status_code: int = 500, error_code: str = "app_error"):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message)


class ConfigurationError(AppBaseError):
    def __init__(self, message: str):
        super().__init__(message=message, status_code=500, error_code="configuration_error")


class ValidationError(AppBaseError):
    def __init__(self, message: str):
        super().__init__(message=message, status_code=400, error_code="validation_error")


class NotFoundError(AppBaseError):
    def __init__(self, message: str):
        super().__init__(message=message, status_code=404, error_code="not_found")


class ExternalServiceError(AppBaseError):
    def __init__(self, message: str):
        super().__init__(message=message, status_code=502, error_code="external_service_error")


def register_exception_handlers(app: FastAPI) -> None:
    """Register global FastAPI exception handlers without leaking tracebacks to clients."""

    @app.exception_handler(AppBaseError)
    async def app_error_handler(_request: Request, exc: AppBaseError) -> JSONResponse:
        logger.warning("%s: %s", exc.error_code, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.error_code, "detail": exc.message},
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "detail": "An internal error occurred.",
            },
        )
