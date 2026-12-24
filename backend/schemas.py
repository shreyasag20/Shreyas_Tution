"""Pydantic schemas for request validation and API responses."""

from __future__ import annotations

from datetime import date
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

EnrollmentStatusLiteral = Literal["Enrolled", "Completed", "Dropped"]
PaymentStatusLiteral = Literal["Paid", "Pending", "Partial", "Refunded"]

PHONE_PATTERN = re.compile(r"^\+?[0-9\-\s]{7,20}$")


def _strip_required(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} must not be empty.")
    return cleaned


def _validate_phone(value: str) -> str:
    cleaned = value.strip()
    if not PHONE_PATTERN.match(cleaned):
        raise ValueError(
            "phone must contain 7-20 characters using digits, spaces, hyphens, or leading '+'."
        )
    digits_only = re.sub(r"\D", "", cleaned)
    if len(digits_only) < 7 or len(digits_only) > 15:
        raise ValueError("phone must contain between 7 and 15 digits.")
    return cleaned


def _validate_iso_date(value: str, field_name: str) -> str:
    cleaned = value.strip()
    try:
        date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid YYYY-MM-DD date.") from exc
    return cleaned


# ---------------------------------------------------------------------------
# Batch Schemas
# ---------------------------------------------------------------------------


class BatchBase(BaseModel):
    batch_name: str = Field(..., min_length=1, max_length=100)
    subject: str = Field(..., min_length=1, max_length=100)
    seat_limit: int = Field(..., gt=0, description="Must be greater than 0")
    start_time: str = Field(..., min_length=1, max_length=50)

    @field_validator("batch_name", "subject", "start_time")
    @classmethod
    def validate_non_empty_strings(cls, v: str, info) -> str:
        return _strip_required(v, info.field_name)


class BatchCreate(BatchBase):
    pass


class BatchUpdate(BaseModel):
    batch_name: str | None = Field(default=None, min_length=1, max_length=100)
    subject: str | None = Field(default=None, min_length=1, max_length=100)
    seat_limit: int | None = Field(default=None, gt=0)
    start_time: str | None = Field(default=None, min_length=1, max_length=50)

    @field_validator("batch_name", "subject", "start_time")
    @classmethod
    def validate_optional_non_empty(cls, v: str | None, info) -> str | None:
        if v is None:
            return None
        return _strip_required(v, info.field_name)


class BatchResponse(BatchBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    enrolled_count: int = 0
    available_seats: int = 0
    occupancy_percent: float = 0.0


# ---------------------------------------------------------------------------
# Enrollment Schemas
# ---------------------------------------------------------------------------


class EnrollmentBase(BaseModel):
    student_name: str = Field(..., min_length=1, max_length=120)
    phone: str = Field(..., min_length=7, max_length=20)
    email: EmailStr | None = None
    subject: str = Field(..., min_length=1, max_length=100)
    batch_id: int = Field(..., gt=0)
    fee: float = Field(..., ge=0, description="Fee must be non-negative")
    enrollment_date: str = Field(..., description="ISO date YYYY-MM-DD")
    status: EnrollmentStatusLiteral = "Enrolled"
    remarks: str | None = Field(default=None, max_length=500)

    @field_validator("student_name", "subject")
    @classmethod
    def validate_required_text(cls, v: str, info) -> str:
        return _strip_required(v, info.field_name)

    @field_validator("phone")
    @classmethod
    def validate_phone_number(cls, v: str) -> str:
        return _validate_phone(v)

    @field_validator("enrollment_date")
    @classmethod
    def validate_enrollment_date(cls, v: str) -> str:
        return _validate_iso_date(v, "enrollment_date")

    @field_validator("email", mode="before")
    @classmethod
    def empty_email_to_none(cls, v: str | None) -> str | None:
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator("remarks", mode="before")
    @classmethod
    def clean_remarks(cls, v: str | None) -> str | None:
        if isinstance(v, str):
            stripped = v.strip()
            return stripped if stripped else None
        return v


class EnrollmentCreate(EnrollmentBase):
    pass


class EnrollmentUpdate(BaseModel):
    student_name: str | None = Field(default=None, min_length=1, max_length=120)
    phone: str | None = Field(default=None, min_length=7, max_length=20)
    email: EmailStr | None = None
    subject: str | None = Field(default=None, min_length=1, max_length=100)
    batch_id: int | None = Field(default=None, gt=0)
    fee: float | None = Field(default=None, ge=0)
    enrollment_date: str | None = None
    status: EnrollmentStatusLiteral | None = None
    remarks: str | None = Field(default=None, max_length=500)

    @field_validator("student_name", "subject")
    @classmethod
    def validate_optional_text(cls, v: str | None, info) -> str | None:
        if v is None:
            return None
        return _strip_required(v, info.field_name)

    @field_validator("phone")
    @classmethod
    def validate_optional_phone(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _validate_phone(v)

    @field_validator("enrollment_date")
    @classmethod
    def validate_optional_date(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _validate_iso_date(v, "enrollment_date")

    @field_validator("email", mode="before")
    @classmethod
    def empty_email_to_none(cls, v: str | None) -> str | None:
        if isinstance(v, str) and not v.strip():
            return None
        return v


class EnrollmentStatusUpdate(BaseModel):
    status: EnrollmentStatusLiteral


class EnrollmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_name: str
    phone: str
    email: str | None
    subject: str
    batch_id: int
    batch_name: str | None = None
    fee: float
    enrollment_date: str
    status: EnrollmentStatusLiteral
    remarks: str | None


# ---------------------------------------------------------------------------
# Fee Payment Schemas
# ---------------------------------------------------------------------------


class FeePaymentBase(BaseModel):
    enrollment_id: int = Field(..., gt=0)
    amount: float = Field(..., gt=0, description="Payment amount must be greater than 0")
    payment_date: str = Field(..., description="ISO date YYYY-MM-DD")
    payment_status: PaymentStatusLiteral = "Paid"

    @field_validator("payment_date")
    @classmethod
    def validate_payment_date(cls, v: str) -> str:
        return _validate_iso_date(v, "payment_date")


class FeePaymentCreate(FeePaymentBase):
    pass


class FeePaymentUpdate(BaseModel):
    amount: float | None = Field(default=None, gt=0)
    payment_date: str | None = None
    payment_status: PaymentStatusLiteral | None = None

    @field_validator("payment_date")
    @classmethod
    def validate_optional_payment_date(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _validate_iso_date(v, "payment_date")


class FeePaymentResponse(FeePaymentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_name: str | None = None


# ---------------------------------------------------------------------------
# Dashboard & Report Schemas
# ---------------------------------------------------------------------------


class BatchUtilizationReport(BaseModel):
    batch_id: int
    batch_name: str
    subject: str
    start_time: str
    seat_limit: int
    enrolled_count: int
    available_seats: int
    utilization_percent: float


class SubjectEnrollmentStat(BaseModel):
    subject: str
    total_enrollments: int
    enrolled_count: int


class MonthlyAdmissionStat(BaseModel):
    month: str
    admissions: int


class BatchCapacityWarning(BaseModel):
    batch_id: int
    batch_name: str
    subject: str
    seat_limit: int
    enrolled_count: int
    available_seats: int
    utilization_percent: float
    severity: Literal["Full", "Near Capacity"]


class DashboardStatsResponse(BaseModel):
    total_enrollments: int
    enrolled_count: int
    completed_count: int
    dropped_count: int
    total_batches: int
    total_seat_capacity: int
    total_available_seats: int
    total_expected_fees: float
    total_collected_fees: float
    total_refunded_fees: float
    total_pending_fees: float
    batch_utilization: list[BatchUtilizationReport]
    subject_enrollments: list[SubjectEnrollmentStat]
    monthly_admissions: list[MonthlyAdmissionStat]
    capacity_warnings: list[BatchCapacityWarning]
    recent_enrollments: list[EnrollmentResponse]


class SubjectSummaryReport(BaseModel):
    subject: str
    total_enrollments: int
    active_enrollments: int
    total_fee: float
    total_collected: float


class StatusSummaryReport(BaseModel):
    status: str
    count: int
    percentage: float
    total_fee: float


class EnrollmentFeeSummary(BaseModel):
    enrollment_id: int
    student_name: str
    subject: str
    batch_name: str
    status: str
    total_fee: float
    total_paid: float
    balance_due: float


class ReportsResponse(BaseModel):
    batch_utilization: list[BatchUtilizationReport]
    subject_summary: list[SubjectSummaryReport]
    status_summary: list[StatusSummaryReport]
    fee_summary: list[EnrollmentFeeSummary]


class MessageResponse(BaseModel):
    message: str
    id: int | None = None
