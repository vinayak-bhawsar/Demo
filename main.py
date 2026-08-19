from fastapi import (
    FastAPI,
    Request,
)

from fastapi.responses import JSONResponse

from app.routes.auth import (
    router as auth_router,
)

from app.routes.rag import (
    router as rag_router,
)

from core.database import (
    check_database_connection,
)

from core.qdrant import (
    check_qdrant_connection,
)

from app.logger import logger

import traceback
from fastapi.exceptions import RequestValidationError

from core.exceptions import AppException
from core.exception_handlers import (
    app_exception_handler,
    validation_exception_handler,
    unexpected_exception_handler,
)
from fastapi.middleware.cors import CORSMiddleware


# =================================================================
# FastAPI Application
# =================================================================

app = FastAPI(
    title="Authentication API",
    version="1.0.0",
)



app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =================================================================
# Global Exception Handler
# =================================================================

@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception,
):
    """
    Catch unexpected exceptions that happen anywhere
    before the endpoint handler or inside the endpoint.
    """

    print()
    print(
        "=================================================="
    )

    print(
        "GLOBAL EXCEPTION HANDLER"
    )

    print(
        "METHOD:",
        request.method,
    )

    print(
        "URL:",
        request.url,
    )

    print(
        "EXCEPTION TYPE:",
        type(exc).__name__,
    )

    print(
        "EXCEPTION:",
        repr(exc),
    )

    print(
        "TRACEBACK:"
    )

    traceback.print_exc()

    print(
        "=================================================="
    )
    print()

    logger.exception(
        "Unhandled application exception."
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": (
                f"{type(exc).__name__}: {exc}"
            ),
        },
    )


# =================================================================
# Startup
# =================================================================

@app.on_event("startup")
def startup_event() -> None:
    """
    Runs when the FastAPI application starts.

    Verifies that the application can connect to
    the database and Qdrant.
    """

    logger.info(
        "Starting application..."
    )

    check_database_connection()

    check_qdrant_connection()

    logger.info(
        "Application started successfully."
    )


# =================================================================
# Routers
# =================================================================

app.include_router(
    auth_router
)

app.include_router(
    rag_router
)

app.add_exception_handler(
    AppException,
    app_exception_handler,
)

app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)

app.add_exception_handler(
    Exception,
    unexpected_exception_handler,
)

