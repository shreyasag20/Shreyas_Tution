"""FastAPI router for fee payment management endpoints."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Query, status

from backend import crud
from backend.database import get_db
from backend.schemas import (
    FeePaymentCreate,
    FeePaymentResponse,
    FeePaymentUpdate,
    MessageResponse,
    PaymentStatusLiteral,
)

router = APIRouter(prefix="/payments", tags=["Fee Payments"])


@router.get(
    "",
    response_model=list[FeePaymentResponse],
    summary="List fee payments",
)
def list_payments(
    enrollment_id: int | None = Query(
        default=None, gt=0, description="Filter by enrollment ID"
    ),
    payment_status: PaymentStatusLiteral | None = Query(
        default=None, description="Filter by payment status"
    ),
    db: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    """Retrieve fee payment records with optional enrollment and status filters."""
    return crud.list_fee_payments(
        db, enrollment_id=enrollment_id, payment_status=payment_status
    )


@router.get(
    "/{payment_id}",
    response_model=FeePaymentResponse,
    summary="Get fee payment by ID",
)
def get_payment(payment_id: int, db: sqlite3.Connection = Depends(get_db)) -> dict:
    """Retrieve a single fee payment record by ID."""
    return crud.get_fee_payment(db, payment_id)


@router.post(
    "",
    response_model=FeePaymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record a fee payment",
)
def create_payment(
    payload: FeePaymentCreate, db: sqlite3.Connection = Depends(get_db)
) -> dict:
    """Create a new fee payment record for an existing enrollment."""
    return crud.create_fee_payment(db, payload)


@router.put(
    "/{payment_id}",
    response_model=FeePaymentResponse,
    summary="Update a fee payment",
)
def update_payment(
    payment_id: int,
    payload: FeePaymentUpdate,
    db: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Update an existing fee payment record."""
    return crud.update_fee_payment(db, payment_id, payload)


@router.delete(
    "/{payment_id}",
    response_model=MessageResponse,
    summary="Delete a fee payment",
)
def delete_payment(payment_id: int, db: sqlite3.Connection = Depends(get_db)) -> dict:
    """Delete a fee payment record."""
    crud.delete_fee_payment(db, payment_id)
    return {"message": "Fee payment deleted successfully.", "id": payment_id}
