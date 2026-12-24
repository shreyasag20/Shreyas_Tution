"""FastAPI router for student enrollment management endpoints."""

from __future__ import annotations

import csv
import io
import sqlite3

from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse

from backend import crud
from backend.database import get_db
from backend.schemas import (
    EnrollmentCreate,
    EnrollmentResponse,
    EnrollmentStatusLiteral,
    EnrollmentStatusUpdate,
    EnrollmentUpdate,
    MessageResponse,
)

router = APIRouter(prefix="/enrollments", tags=["Enrollments"])


@router.get(
    "",
    response_model=list[EnrollmentResponse],
    summary="List, search, and filter enrollments",
)
def list_enrollments(
    search: str | None = Query(
        default=None, description="Case-insensitive search by student name"
    ),
    subject: str | None = Query(default=None, description="Filter by subject"),
    batch_id: int | None = Query(default=None, gt=0, description="Filter by batch ID"),
    enrollment_status: EnrollmentStatusLiteral | None = Query(
        default=None,
        alias="status",
        description="Filter by status (Enrolled, Completed, Dropped)",
    ),
    start_date: str | None = Query(
        default=None, description="Filter enrollment_date >= YYYY-MM-DD"
    ),
    end_date: str | None = Query(
        default=None, description="Filter enrollment_date <= YYYY-MM-DD"
    ),
    sort_by: Literal["id", "student_name", "subject", "fee", "enrollment_date", "status"] = Query(
        default="id", description="Field to sort by"
    ),
    sort_order: Literal["asc", "desc"] = Query(
        default="desc", description="Sort direction (asc or desc)"
    ),
    db: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    """Retrieve all enrollments with optional name search, filters, date range, and sorting."""
    return crud.list_enrollments(
        db,
        search=search,
        subject=subject,
        batch_id=batch_id,
        status=enrollment_status,
        start_date=start_date,
        end_date=end_date,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get(
    "/export/csv",
    summary="Export all or filtered student enrollments to CSV",
)
def export_enrollments_csv(
    search: str | None = Query(default=None),
    subject: str | None = Query(default=None),
    batch_id: int | None = Query(default=None, gt=0),
    enrollment_status: EnrollmentStatusLiteral | None = Query(
        default=None, alias="status"
    ),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    sort_by: Literal["id", "student_name", "subject", "fee", "enrollment_date", "status"] = Query(
        default="id"
    ),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    db: sqlite3.Connection = Depends(get_db),
) -> StreamingResponse:
    """Stream student enrollment records as a downloadable CSV file."""
    rows = crud.list_enrollments(
        db,
        search=search,
        subject=subject,
        batch_id=batch_id,
        status=enrollment_status,
        start_date=start_date,
        end_date=end_date,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    buffer = io.StringIO()
    fieldnames = [
        "id",
        "student_name",
        "phone",
        "email",
        "subject",
        "batch_id",
        "batch_name",
        "fee",
        "enrollment_date",
        "status",
        "remarks",
    ]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row.get(k) for k in fieldnames})
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=student_enrollments.csv"},
    )


@router.get(
    "/{enrollment_id}",
    response_model=EnrollmentResponse,
    summary="Get enrollment by ID",
)
def get_enrollment(
    enrollment_id: int, db: sqlite3.Connection = Depends(get_db)
) -> dict:
    """Retrieve a single enrollment record by ID."""
    return crud.get_enrollment(db, enrollment_id)


@router.post(
    "",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new enrollment",
)
def create_enrollment(
    payload: EnrollmentCreate, db: sqlite3.Connection = Depends(get_db)
) -> dict:
    """Enroll a student in a batch. Returns HTTP 400 if the batch is full."""
    return crud.create_enrollment(db, payload)


@router.put(
    "/{enrollment_id}",
    response_model=EnrollmentResponse,
    summary="Update an enrollment",
)
def update_enrollment(
    enrollment_id: int,
    payload: EnrollmentUpdate,
    db: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Update enrollment details while enforcing batch seat limits without double-counting."""
    return crud.update_enrollment(db, enrollment_id, payload)


@router.patch(
    "/{enrollment_id}/status",
    response_model=EnrollmentResponse,
    summary="Update enrollment status",
)
def update_enrollment_status(
    enrollment_id: int,
    payload: EnrollmentStatusUpdate,
    db: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Change enrollment status (Enrolled, Completed, Dropped); releases or checks seats."""
    return crud.update_enrollment_status(db, enrollment_id, payload.status)


@router.delete(
    "/{enrollment_id}",
    response_model=MessageResponse,
    summary="Delete an enrollment",
)
def delete_enrollment(
    enrollment_id: int, db: sqlite3.Connection = Depends(get_db)
) -> dict:
    """Delete an enrollment and its associated fee payments."""
    crud.delete_enrollment(db, enrollment_id)
    return {"message": "Enrollment deleted successfully.", "id": enrollment_id}
