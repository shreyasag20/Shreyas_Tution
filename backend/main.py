"""FastAPI application entry point for Tuition Class Enrollment Manager."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from backend.crud import BusinessRuleError, ConflictError, NotFoundError
from backend.database import init_db
from backend.routers import batches, dashboard, enrollments, payments


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize the SQLite database automatically when the app starts."""
    init_db()
    yield


app = FastAPI(
    title="Tuition Class Enrollment Manager API",
    description=(
        "REST API for managing tuition batches, student enrollments, "
        "fee payments, dashboard metrics, and reports."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


@app.exception_handler(NotFoundError)
async def not_found_handler(_: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc)},
    )


@app.exception_handler(ConflictError)
async def conflict_handler(_: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": str(exc)},
    )


@app.exception_handler(BusinessRuleError)
async def business_rule_handler(_: Request, exc: BusinessRuleError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)},
    )


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    """Root endpoint pointing to API documentation and health check."""
    return {
        "message": "Tuition Class Enrollment Manager API",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Health"], summary="Health check")
def health_check() -> dict[str, str]:
    """Basic health check endpoint."""
    return {"status": "ok"}


app.include_router(batches.router)
app.include_router(enrollments.router)
app.include_router(payments.router)
app.include_router(dashboard.router)
