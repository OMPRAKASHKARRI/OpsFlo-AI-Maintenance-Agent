"""Application errors and the HTTP handlers that render them."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)


class AppError(Exception):
    status_code = 500
    code = "internal_error"
    message = "An unexpected error occurred."

    def __init__(self, message: str | None = None, details: list | None = None):
        super().__init__(message or self.message)
        self.message = message or self.message
        self.details = details


class NotFoundError(AppError):
    status_code, code, message = 404, "not_found", "Resource not found."


class DatabaseError(AppError):
    status_code, code, message = 503, "database_error", "The database operation failed."


class LLMUnavailableError(AppError):
    status_code, code, message = 503, "llm_unavailable", "The language model is unavailable."


class LLMTimeoutError(AppError):
    status_code, code, message = 504, "llm_timeout", "The language model timed out."


class LLMRateLimitError(AppError):
    status_code, code, message = 429, "llm_rate_limited", "Rate limit reached. Try again later."


class LLMInvalidResponseError(AppError):
    status_code, code, message = 502, "llm_invalid_response", "The model returned an invalid response."


class InvalidToolArgumentsError(AppError):
    status_code, code, message = 422, "invalid_tool_arguments", "Tool arguments failed validation."


class UnknownToolError(AppError):
    status_code, code, message = 502, "unknown_tool", "The model requested an unknown function."


def _error(status: int, code: str, message: str, details: list | None = None) -> JSONResponse:
    body = {"status": "error", "error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return JSONResponse(status_code=status, content=body)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    def app_error(_: Request, exc: AppError):
        return _error(exc.status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    def invalid_request(_: Request, exc: RequestValidationError):
        # Do not echo the (untrusted, possibly huge) input back to the caller.
        details = [{"field": ".".join(map(str, e["loc"])), "issue": e["msg"]} for e in exc.errors()]
        return _error(422, "validation_error", "Request validation failed.", details)

    @app.exception_handler(SQLAlchemyError)
    def database_error(_: Request, exc: SQLAlchemyError):
        logger.error("Database error: %s", type(exc).__name__)
        return _error(503, DatabaseError.code, DatabaseError.message)

    @app.exception_handler(Exception)
    def unexpected(_: Request, exc: Exception):
        logger.error("Unhandled error: %s", type(exc).__name__)
        return _error(500, AppError.code, AppError.message)


class ToolSelectionRejected(LLMInvalidResponseError):
    """The provider rejected a request during native tool selection."""

    def __init__(self, provider_code: str):
        super().__init__()
        self.provider_code = provider_code
