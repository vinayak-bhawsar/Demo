from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from core.exceptions import AppException


def app_exception_handler(
    request: Request,
    exc: AppException,
) -> JSONResponse:
    """
    Handle all application-specific exceptions.
    """

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "status_code": exc.status_code,
            "message": exc.message,
            "data": None,
            "error": {
                "type": exc.error_type,
                "detail": exc.detail,
            },
        },
    )


def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """
    Handle FastAPI/Pydantic request validation errors.
    """

    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "status_code": 422,
            "message": "Request validation failed.",
            "data": None,
            "error": {
                "type": "VALIDATION_ERROR",
                "detail": exc.errors(),
            },
        },
    )


def unexpected_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """
    Handle unexpected application errors.

    Do not expose internal stack traces to the client.
    """

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "status_code": 500,
            "message": "Internal server error.",
            "data": None,
            "error": {
                "type": "INTERNAL_SERVER_ERROR",
                "detail": "An unexpected error occurred.",
            },
        },
    )