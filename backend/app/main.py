"""
MailClean Pro — FastAPI application entry point.

Phase 8 hardening:
  - Security headers middleware (X-Content-Type-Options, X-Frame-Options, etc.)
  - Request body size limit middleware (11 MB ceiling)
  - Structured exception handlers for 404, 405, 413, 422, 429, 500
  - Background cleanup worker (expires inputs + jobs)
  - Graceful thread-pool shutdown on application stop
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.api.v1.input import router as input_router
from app.api.v1.verification import router as verification_router
from app.api.v1.download import router as download_router
from app.middleware.security import SecurityHeadersMiddleware
from app.middleware.request_size import RequestSizeLimitMiddleware
from app.workers.cleanup_worker import start_cleanup_worker, stop_cleanup_worker

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT,
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan (startup + shutdown)
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage startup and graceful shutdown."""
    # ---- STARTUP ----
    logger.info("Starting %s v%s", settings.APP_NAME, settings.APP_VERSION)
    logger.info("Debug: %s | Workers: %d | SMTP: %s",
                settings.DEBUG, settings.MAX_WORKERS,
                "on" if settings.ENABLE_SMTP_CHECK else "off")

    start_cleanup_worker()

    yield  # application runs here

    # ---- SHUTDOWN ----
    logger.info("Shutting down %s", settings.APP_NAME)
    stop_cleanup_worker()

    # Gracefully shut down the verification thread pool if it was started
    try:
        import app.workers.verification_worker as vw
        if vw._executor is not None:
            vw._executor.shutdown(wait=False)
            vw._executor = None  # allow recreation on next startup / test run
            logger.info("Verification thread pool shut down")
    except Exception as exc:
        logger.warning("Thread pool shutdown error: %s", exc)


# ---------------------------------------------------------------------------
# App instance
# ---------------------------------------------------------------------------

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Bulk Email Verification & Cleaning Tool — "
        "upload a CSV/XLSX or paste addresses, verify syntax/DNS/MX, "
        "then download the clean list."
    ),
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# Middleware  (order matters: outermost = first to process requests)
# ---------------------------------------------------------------------------

# 1. Security headers on every response
app.add_middleware(SecurityHeadersMiddleware)

# 2. Request body size limit (before CORS so giant pre-flights are also blocked)
app.add_middleware(RequestSizeLimitMiddleware)

# 3. CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "Accept"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(input_router, prefix="/api/v1")
app.include_router(verification_router, prefix="/api/v1")
app.include_router(download_router, prefix="/api/v1")

# ---------------------------------------------------------------------------
# Exception handlers
# ---------------------------------------------------------------------------

def _error_body(status_code: int, detail: str) -> dict:
    return {"error": True, "status_code": status_code, "detail": detail}


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """422 — pydantic validation failures, returned as a clean list of field errors."""
    errors = []
    for e in exc.errors():
        field = " → ".join(str(loc) for loc in e["loc"])
        errors.append({"field": field, "message": e["msg"]})
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"error": True, "status_code": 422, "detail": "Validation error", "errors": errors},
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Structured JSON for all HTTPExceptions (404, 405, 409, etc.)."""
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_body(exc.status_code, exc.detail),
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """500 — catch-all; never leak internal details to the client."""
    logger.error("Unhandled exception on %s %s: %s", request.method, request.url, exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content=_error_body(500, "An unexpected error occurred. Please try again."),
    )

# ---------------------------------------------------------------------------
# Root + health endpoints
# ---------------------------------------------------------------------------

@app.get("/", include_in_schema=False)
async def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "company": settings.COMPANY_NAME,
        "status": "running",
        "docs": "/api/docs",
    }


@app.get("/health", tags=["ops"])
async def health_check():
    """Liveness probe — returns 200 when the application is running."""
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }
