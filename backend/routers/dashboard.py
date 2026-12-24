"""FastAPI router for dashboard statistics and analytical reports."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Query

from backend import crud
from backend.database import get_db
from backend.schemas import DashboardStatsResponse, ReportsResponse

router = APIRouter(tags=["Dashboard & Reports"])


@router.get(
    "/dashboard/stats",
    response_model=DashboardStatsResponse,
    summary="Get dashboard statistics",
)
def get_dashboard_stats(db: sqlite3.Connection = Depends(get_db)) -> dict:
    """Retrieve enrollment counts, seat capacity, fee totals, and batch utilization."""
    return crud.get_dashboard_stats(db)


@router.get(
    "/reports",
    response_model=ReportsResponse,
    summary="Get enrollment and fee reports",
)
def get_reports(
    start_date: str | None = Query(
        default=None, description="Filter enrollment_date >= YYYY-MM-DD"
    ),
    end_date: str | None = Query(
        default=None, description="Filter enrollment_date <= YYYY-MM-DD"
    ),
    db: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Retrieve batch utilization, subject summary, status summary, and fee balance reports."""
    return crud.get_reports(db, start_date=start_date, end_date=end_date)
