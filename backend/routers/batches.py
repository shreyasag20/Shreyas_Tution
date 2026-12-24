"""FastAPI router for batch management endpoints."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, status

from backend import crud
from backend.database import get_db
from backend.schemas import BatchCreate, BatchResponse, BatchUpdate, MessageResponse

router = APIRouter(prefix="/batches", tags=["Batches"])


@router.get("", response_model=list[BatchResponse], summary="List all batches")
def list_batches(db: sqlite3.Connection = Depends(get_db)) -> list[dict]:
    """Retrieve all tuition batches with current enrollment counts and available seats."""
    return crud.list_batches(db)


@router.get("/{batch_id}", response_model=BatchResponse, summary="Get batch by ID")
def get_batch(batch_id: int, db: sqlite3.Connection = Depends(get_db)) -> dict:
    """Retrieve a single batch by its ID."""
    return crud.get_batch(db, batch_id)


@router.post(
    "",
    response_model=BatchResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new batch",
)
def create_batch(
    payload: BatchCreate, db: sqlite3.Connection = Depends(get_db)
) -> dict:
    """Create a new tuition batch with a positive seat limit."""
    return crud.create_batch(db, payload)


@router.put("/{batch_id}", response_model=BatchResponse, summary="Update a batch")
def update_batch(
    batch_id: int,
    payload: BatchUpdate,
    db: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Update batch details; prevents shrinking seat_limit below active enrollments."""
    return crud.update_batch(db, batch_id, payload)


@router.delete("/{batch_id}", response_model=MessageResponse, summary="Delete a batch")
def delete_batch(batch_id: int, db: sqlite3.Connection = Depends(get_db)) -> dict:
    """Delete a batch if it has no associated enrollments."""
    crud.delete_batch(db, batch_id)
    return {"message": "Batch deleted successfully.", "id": batch_id}
