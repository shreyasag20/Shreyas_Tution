"""Domain constants and typed data structures for Tuition Class Enrollment Manager."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

EnrollmentStatus = Literal["Enrolled", "Completed", "Dropped"]
PaymentStatus = Literal["Paid", "Pending", "Partial", "Refunded"]

VALID_ENROLLMENT_STATUSES: tuple[str, ...] = ("Enrolled", "Completed", "Dropped")
VALID_PAYMENT_STATUSES: tuple[str, ...] = ("Paid", "Pending", "Partial", "Refunded")


@dataclass(slots=True)
class BatchRecord:
    """Represents a row in the batches table."""

    id: int
    batch_name: str
    subject: str
    seat_limit: int
    start_time: str


@dataclass(slots=True)
class EnrollmentRecord:
    """Represents a row in the enrollments table."""

    id: int
    student_name: str
    phone: str
    email: str | None
    subject: str
    batch_id: int
    fee: float
    enrollment_date: str
    status: str
    remarks: str | None


@dataclass(slots=True)
class FeePaymentRecord:
    """Represents a row in the fee_payments table."""

    id: int
    enrollment_id: int
    amount: float
    payment_date: str
    payment_status: str
