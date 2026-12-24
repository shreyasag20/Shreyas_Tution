"""Database CRUD operations and business rule enforcement."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.schemas import (
    BatchCreate,
    BatchUpdate,
    EnrollmentCreate,
    EnrollmentUpdate,
    FeePaymentCreate,
    FeePaymentUpdate,
)


class NotFoundError(Exception):
    """Raised when a requested resource does not exist."""


class ConflictError(Exception):
    """Raised when an operation violates a uniqueness or referential constraint."""


class BusinessRuleError(Exception):
    """Raised when a domain business rule (e.g., seat limit) is violated."""


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------


def _begin_immediate(conn: sqlite3.Connection) -> None:
    """Acquire a write lock immediately so seat-limit checks are atomic."""
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE;")


def _get_batch_row(conn: sqlite3.Connection, batch_id: int) -> sqlite3.Row:
    row = conn.execute(
        "SELECT id, batch_name, subject, seat_limit, start_time FROM batches WHERE id = ?;",
        (batch_id,),
    ).fetchone()
    if row is None:
        raise NotFoundError(f"Batch with id {batch_id} not found.")
    return row


def _count_active_enrolled(
    conn: sqlite3.Connection,
    batch_id: int,
    exclude_enrollment_id: int | None = None,
) -> int:
    if exclude_enrollment_id is not None:
        row = conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM enrollments
            WHERE batch_id = ? AND status = 'Enrolled' AND id != ?;
            """,
            (batch_id, exclude_enrollment_id),
        ).fetchone()
    else:
        row = conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM enrollments
            WHERE batch_id = ? AND status = 'Enrolled';
            """,
            (batch_id,),
        ).fetchone()
    return int(row["cnt"])


def _ensure_batch_has_seat(
    conn: sqlite3.Connection,
    batch_id: int,
    exclude_enrollment_id: int | None = None,
) -> sqlite3.Row:
    batch = _get_batch_row(conn, batch_id)
    active_count = _count_active_enrolled(conn, batch_id, exclude_enrollment_id)
    if active_count >= batch["seat_limit"]:
        raise BusinessRuleError(
            f"Batch '{batch['batch_name']}' is full "
            f"(seat limit: {batch['seat_limit']}, currently enrolled: {active_count})."
        )
    return batch


def _row_to_batch_dict(row: sqlite3.Row) -> dict[str, Any]:
    seat_limit = int(row["seat_limit"])
    enrolled_count = int(row["enrolled_count"])
    occupancy_percent = (
        round((enrolled_count / seat_limit) * 100, 2) if seat_limit > 0 else 0.0
    )
    return {
        "id": int(row["id"]),
        "batch_name": row["batch_name"],
        "subject": row["subject"],
        "seat_limit": seat_limit,
        "start_time": row["start_time"],
        "enrolled_count": enrolled_count,
        "available_seats": max(seat_limit - enrolled_count, 0),
        "occupancy_percent": occupancy_percent,
    }


# ---------------------------------------------------------------------------
# Batch CRUD
# ---------------------------------------------------------------------------


def list_batches(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT
            b.id,
            b.batch_name,
            b.subject,
            b.seat_limit,
            b.start_time,
            COUNT(CASE WHEN e.status = 'Enrolled' THEN 1 END) AS enrolled_count
        FROM batches b
        LEFT JOIN enrollments e ON e.batch_id = b.id
        GROUP BY b.id
        ORDER BY b.id ASC;
        """
    ).fetchall()
    return [_row_to_batch_dict(row) for row in rows]


def get_batch(conn: sqlite3.Connection, batch_id: int) -> dict[str, Any]:
    row = conn.execute(
        """
        SELECT
            b.id,
            b.batch_name,
            b.subject,
            b.seat_limit,
            b.start_time,
            COUNT(CASE WHEN e.status = 'Enrolled' THEN 1 END) AS enrolled_count
        FROM batches b
        LEFT JOIN enrollments e ON e.batch_id = b.id
        WHERE b.id = ?
        GROUP BY b.id;
        """,
        (batch_id,),
    ).fetchone()
    if row is None:
        raise NotFoundError(f"Batch with id {batch_id} not found.")
    return _row_to_batch_dict(row)


def create_batch(conn: sqlite3.Connection, payload: BatchCreate) -> dict[str, Any]:
    try:
        cursor = conn.execute(
            """
            INSERT INTO batches (batch_name, subject, seat_limit, start_time)
            VALUES (?, ?, ?, ?);
            """,
            (payload.batch_name, payload.subject, payload.seat_limit, payload.start_time),
        )
    except sqlite3.IntegrityError as exc:
        raise ConflictError(
            f"Batch with name '{payload.batch_name}' already exists."
        ) from exc

    return get_batch(conn, int(cursor.lastrowid))


def update_batch(
    conn: sqlite3.Connection, batch_id: int, payload: BatchUpdate
) -> dict[str, Any]:
    _begin_immediate(conn)
    existing = _get_batch_row(conn, batch_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return get_batch(conn, batch_id)

    new_seat_limit = updates.get("seat_limit", existing["seat_limit"])
    active_count = _count_active_enrolled(conn, batch_id)
    if new_seat_limit < active_count:
        raise BusinessRuleError(
            f"Cannot reduce seat limit to {new_seat_limit}; "
            f"{active_count} students are currently enrolled in this batch."
        )

    merged = {
        "batch_name": updates.get("batch_name", existing["batch_name"]),
        "subject": updates.get("subject", existing["subject"]),
        "seat_limit": new_seat_limit,
        "start_time": updates.get("start_time", existing["start_time"]),
    }

    try:
        conn.execute(
            """
            UPDATE batches
            SET batch_name = ?, subject = ?, seat_limit = ?, start_time = ?
            WHERE id = ?;
            """,
            (
                merged["batch_name"],
                merged["subject"],
                merged["seat_limit"],
                merged["start_time"],
                batch_id,
            ),
        )
    except sqlite3.IntegrityError as exc:
        raise ConflictError(
            f"Batch with name '{merged['batch_name']}' already exists."
        ) from exc

    return get_batch(conn, batch_id)


def delete_batch(conn: sqlite3.Connection, batch_id: int) -> None:
    _get_batch_row(conn, batch_id)
    try:
        conn.execute("DELETE FROM batches WHERE id = ?;", (batch_id,))
    except sqlite3.IntegrityError as exc:
        raise ConflictError(
            "Cannot delete batch because it has existing enrollments."
        ) from exc


# ---------------------------------------------------------------------------
# Enrollment CRUD
# ---------------------------------------------------------------------------


SORT_COLUMN_MAP: dict[str, str] = {
    "id": "e.id",
    "student_name": "LOWER(e.student_name)",
    "subject": "LOWER(e.subject)",
    "fee": "e.fee",
    "enrollment_date": "e.enrollment_date",
    "status": "e.status",
}


def _ensure_no_duplicate_enrollment(
    conn: sqlite3.Connection,
    student_name: str,
    phone: str,
    batch_id: int,
    exclude_enrollment_id: int | None = None,
) -> None:
    """Prevent enrolling the same student (name + phone) twice in the same batch as Enrolled."""
    if exclude_enrollment_id is not None:
        dup = conn.execute(
            """
            SELECT id FROM enrollments
            WHERE LOWER(student_name) = ? AND phone = ? AND batch_id = ?
              AND status = 'Enrolled' AND id != ?;
            """,
            (student_name.strip().lower(), phone.strip(), batch_id, exclude_enrollment_id),
        ).fetchone()
    else:
        dup = conn.execute(
            """
            SELECT id FROM enrollments
            WHERE LOWER(student_name) = ? AND phone = ? AND batch_id = ?
              AND status = 'Enrolled';
            """,
            (student_name.strip().lower(), phone.strip(), batch_id),
        ).fetchone()
    if dup is not None:
        raise ConflictError(
            f"Student '{student_name}' ({phone}) is already actively enrolled in this batch."
        )


def list_enrollments(
    conn: sqlite3.Connection,
    search: str | None = None,
    subject: str | None = None,
    batch_id: int | None = None,
    status: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    sort_by: str = "id",
    sort_order: str = "desc",
) -> list[dict[str, Any]]:
    query = """
        SELECT
            e.id,
            e.student_name,
            e.phone,
            e.email,
            e.subject,
            e.batch_id,
            b.batch_name,
            e.fee,
            e.enrollment_date,
            e.status,
            e.remarks
        FROM enrollments e
        JOIN batches b ON b.id = e.batch_id
        WHERE 1 = 1
    """
    params: list[Any] = []

    if search and search.strip():
        pattern = f"%{search.strip().lower()}%"
        query += (
            " AND (LOWER(e.student_name) LIKE ? "
            "OR LOWER(e.phone) LIKE ? "
            "OR LOWER(COALESCE(e.email, '')) LIKE ? "
            "OR LOWER(e.subject) LIKE ?)"
        )
        params.extend([pattern, pattern, pattern, pattern])

    if subject and subject.strip():
        query += " AND LOWER(e.subject) = ?"
        params.append(subject.strip().lower())

    if batch_id is not None:
        query += " AND e.batch_id = ?"
        params.append(batch_id)

    if status and status.strip():
        query += " AND e.status = ?"
        params.append(status.strip())

    if start_date and start_date.strip():
        query += " AND e.enrollment_date >= ?"
        params.append(start_date.strip())

    if end_date and end_date.strip():
        query += " AND e.enrollment_date <= ?"
        params.append(end_date.strip())

    order_col = SORT_COLUMN_MAP.get(sort_by, "e.id")
    order_dir = "ASC" if sort_order.lower() == "asc" else "DESC"
    query += f" ORDER BY {order_col} {order_dir};"
    rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def get_enrollment(conn: sqlite3.Connection, enrollment_id: int) -> dict[str, Any]:
    row = conn.execute(
        """
        SELECT
            e.id,
            e.student_name,
            e.phone,
            e.email,
            e.subject,
            e.batch_id,
            b.batch_name,
            e.fee,
            e.enrollment_date,
            e.status,
            e.remarks
        FROM enrollments e
        JOIN batches b ON b.id = e.batch_id
        WHERE e.id = ?;
        """,
        (enrollment_id,),
    ).fetchone()
    if row is None:
        raise NotFoundError(f"Enrollment with id {enrollment_id} not found.")
    return dict(row)


def create_enrollment(
    conn: sqlite3.Connection, payload: EnrollmentCreate
) -> dict[str, Any]:
    _begin_immediate(conn)
    _get_batch_row(conn, payload.batch_id)

    if payload.status == "Enrolled":
        _ensure_no_duplicate_enrollment(
            conn, payload.student_name, payload.phone, payload.batch_id
        )
        _ensure_batch_has_seat(conn, payload.batch_id)

    cursor = conn.execute(
        """
        INSERT INTO enrollments (
            student_name, phone, email, subject, batch_id,
            fee, enrollment_date, status, remarks
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            payload.student_name,
            payload.phone,
            payload.email,
            payload.subject,
            payload.batch_id,
            payload.fee,
            payload.enrollment_date,
            payload.status,
            payload.remarks,
        ),
    )
    return get_enrollment(conn, int(cursor.lastrowid))


def update_enrollment(
    conn: sqlite3.Connection,
    enrollment_id: int,
    payload: EnrollmentUpdate,
) -> dict[str, Any]:
    _begin_immediate(conn)
    existing = get_enrollment(conn, enrollment_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return existing

    target_batch_id = updates.get("batch_id", existing["batch_id"])
    target_status = updates.get("status", existing["status"])

    _get_batch_row(conn, target_batch_id)

    # Exclude current enrollment_id so updating a student in the same batch
    # never counts the same student twice.
    if target_status == "Enrolled":
        _ensure_batch_has_seat(
            conn, target_batch_id, exclude_enrollment_id=enrollment_id
        )

    merged = {
        "student_name": updates.get("student_name", existing["student_name"]),
        "phone": updates.get("phone", existing["phone"]),
        "email": updates.get("email", existing["email"]),
        "subject": updates.get("subject", existing["subject"]),
        "batch_id": target_batch_id,
        "fee": updates.get("fee", existing["fee"]),
        "enrollment_date": updates.get("enrollment_date", existing["enrollment_date"]),
        "status": target_status,
        "remarks": updates.get("remarks", existing["remarks"]),
    }

    conn.execute(
        """
        UPDATE enrollments
        SET student_name = ?,
            phone = ?,
            email = ?,
            subject = ?,
            batch_id = ?,
            fee = ?,
            enrollment_date = ?,
            status = ?,
            remarks = ?
        WHERE id = ?;
        """,
        (
            merged["student_name"],
            merged["phone"],
            merged["email"],
            merged["subject"],
            merged["batch_id"],
            merged["fee"],
            merged["enrollment_date"],
            merged["status"],
            merged["remarks"],
            enrollment_id,
        ),
    )
    return get_enrollment(conn, enrollment_id)


def update_enrollment_status(
    conn: sqlite3.Connection, enrollment_id: int, new_status: str
) -> dict[str, Any]:
    _begin_immediate(conn)
    existing = get_enrollment(conn, enrollment_id)

    if new_status == "Enrolled":
        _ensure_batch_has_seat(
            conn, existing["batch_id"], exclude_enrollment_id=enrollment_id
        )

    conn.execute(
        "UPDATE enrollments SET status = ? WHERE id = ?;",
        (new_status, enrollment_id),
    )
    return get_enrollment(conn, enrollment_id)


def delete_enrollment(conn: sqlite3.Connection, enrollment_id: int) -> None:
    get_enrollment(conn, enrollment_id)
    conn.execute("DELETE FROM enrollments WHERE id = ?;", (enrollment_id,))


# ---------------------------------------------------------------------------
# Fee Payment CRUD
# ---------------------------------------------------------------------------


def list_fee_payments(
    conn: sqlite3.Connection,
    enrollment_id: int | None = None,
    payment_status: str | None = None,
) -> list[dict[str, Any]]:
    query = """
        SELECT
            fp.id,
            fp.enrollment_id,
            e.student_name,
            fp.amount,
            fp.payment_date,
            fp.payment_status
        FROM fee_payments fp
        JOIN enrollments e ON e.id = fp.enrollment_id
        WHERE 1 = 1
    """
    params: list[Any] = []

    if enrollment_id is not None:
        query += " AND fp.enrollment_id = ?"
        params.append(enrollment_id)

    if payment_status and payment_status.strip():
        query += " AND fp.payment_status = ?"
        params.append(payment_status.strip())

    query += " ORDER BY fp.id DESC;"
    rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def get_fee_payment(conn: sqlite3.Connection, payment_id: int) -> dict[str, Any]:
    row = conn.execute(
        """
        SELECT
            fp.id,
            fp.enrollment_id,
            e.student_name,
            fp.amount,
            fp.payment_date,
            fp.payment_status
        FROM fee_payments fp
        JOIN enrollments e ON e.id = fp.enrollment_id
        WHERE fp.id = ?;
        """,
        (payment_id,),
    ).fetchone()
    if row is None:
        raise NotFoundError(f"Fee payment with id {payment_id} not found.")
    return dict(row)


def create_fee_payment(
    conn: sqlite3.Connection, payload: FeePaymentCreate
) -> dict[str, Any]:
    get_enrollment(conn, payload.enrollment_id)
    cursor = conn.execute(
        """
        INSERT INTO fee_payments (enrollment_id, amount, payment_date, payment_status)
        VALUES (?, ?, ?, ?);
        """,
        (
            payload.enrollment_id,
            payload.amount,
            payload.payment_date,
            payload.payment_status,
        ),
    )
    return get_fee_payment(conn, int(cursor.lastrowid))


def update_fee_payment(
    conn: sqlite3.Connection, payment_id: int, payload: FeePaymentUpdate
) -> dict[str, Any]:
    existing = get_fee_payment(conn, payment_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return existing

    merged = {
        "amount": updates.get("amount", existing["amount"]),
        "payment_date": updates.get("payment_date", existing["payment_date"]),
        "payment_status": updates.get("payment_status", existing["payment_status"]),
    }

    conn.execute(
        """
        UPDATE fee_payments
        SET amount = ?, payment_date = ?, payment_status = ?
        WHERE id = ?;
        """,
        (
            merged["amount"],
            merged["payment_date"],
            merged["payment_status"],
            payment_id,
        ),
    )
    return get_fee_payment(conn, payment_id)


def delete_fee_payment(conn: sqlite3.Connection, payment_id: int) -> None:
    get_fee_payment(conn, payment_id)
    conn.execute("DELETE FROM fee_payments WHERE id = ?;", (payment_id,))


# ---------------------------------------------------------------------------
# Dashboard & Reports
# ---------------------------------------------------------------------------


def _build_batch_utilization(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    batches = list_batches(conn)
    utilization: list[dict[str, Any]] = []
    for b in batches:
        seat_limit = b["seat_limit"]
        enrolled = b["enrolled_count"]
        pct = round((enrolled / seat_limit) * 100, 2) if seat_limit > 0 else 0.0
        utilization.append(
            {
                "batch_id": b["id"],
                "batch_name": b["batch_name"],
                "subject": b["subject"],
                "start_time": b["start_time"],
                "seat_limit": seat_limit,
                "enrolled_count": enrolled,
                "available_seats": b["available_seats"],
                "utilization_percent": pct,
            }
        )
    return utilization


def get_dashboard_stats(conn: sqlite3.Connection) -> dict[str, Any]:
    counts = conn.execute(
        """
        SELECT
            COUNT(*) AS total_enrollments,
            COUNT(CASE WHEN status = 'Enrolled' THEN 1 END) AS enrolled_count,
            COUNT(CASE WHEN status = 'Completed' THEN 1 END) AS completed_count,
            COUNT(CASE WHEN status = 'Dropped' THEN 1 END) AS dropped_count,
            COALESCE(SUM(CASE WHEN status != 'Dropped' THEN fee ELSE 0 END), 0.0) AS expected_fees
        FROM enrollments;
        """
    ).fetchone()

    payments = conn.execute(
        """
        SELECT
            COALESCE(SUM(CASE WHEN payment_status IN ('Paid', 'Partial') THEN amount ELSE 0 END), 0.0) AS collected_fees,
            COALESCE(SUM(CASE WHEN payment_status = 'Refunded' THEN amount ELSE 0 END), 0.0) AS refunded_fees
        FROM fee_payments;
        """
    ).fetchone()

    batch_utilization = _build_batch_utilization(conn)
    total_capacity = sum(b["seat_limit"] for b in batch_utilization)
    total_available = sum(b["available_seats"] for b in batch_utilization)

    expected_fees = round(float(counts["expected_fees"]), 2)
    collected_fees = round(float(payments["collected_fees"]), 2)
    refunded_fees = round(float(payments["refunded_fees"]), 2)
    pending_fees = round(max(expected_fees - collected_fees, 0.0), 2)

    subject_rows = conn.execute(
        """
        SELECT
            subject,
            COUNT(*) AS total_enrollments,
            COUNT(CASE WHEN status = 'Enrolled' THEN 1 END) AS enrolled_count
        FROM enrollments
        GROUP BY subject
        ORDER BY total_enrollments DESC, subject ASC;
        """
    ).fetchall()
    subject_enrollments = [
        {
            "subject": row["subject"],
            "total_enrollments": int(row["total_enrollments"]),
            "enrolled_count": int(row["enrolled_count"]),
        }
        for row in subject_rows
    ]

    monthly_rows = conn.execute(
        """
        SELECT
            SUBSTR(enrollment_date, 1, 7) AS month,
            COUNT(*) AS admissions
        FROM enrollments
        GROUP BY SUBSTR(enrollment_date, 1, 7)
        ORDER BY month ASC;
        """
    ).fetchall()
    monthly_admissions = [
        {"month": row["month"], "admissions": int(row["admissions"])}
        for row in monthly_rows
    ]

    capacity_warnings = [
        {
            "batch_id": b["batch_id"],
            "batch_name": b["batch_name"],
            "subject": b["subject"],
            "seat_limit": b["seat_limit"],
            "enrolled_count": b["enrolled_count"],
            "available_seats": b["available_seats"],
            "utilization_percent": b["utilization_percent"],
            "severity": "Full" if b["available_seats"] == 0 else "Near Capacity",
        }
        for b in batch_utilization
        if b["available_seats"] == 0 or b["utilization_percent"] >= 80.0
    ]

    recent_enrollments = list_enrollments(conn)[:5]

    return {
        "total_enrollments": int(counts["total_enrollments"]),
        "enrolled_count": int(counts["enrolled_count"]),
        "completed_count": int(counts["completed_count"]),
        "dropped_count": int(counts["dropped_count"]),
        "total_batches": len(batch_utilization),
        "total_seat_capacity": total_capacity,
        "total_available_seats": total_available,
        "total_expected_fees": expected_fees,
        "total_collected_fees": collected_fees,
        "total_refunded_fees": refunded_fees,
        "total_pending_fees": pending_fees,
        "batch_utilization": batch_utilization,
        "subject_enrollments": subject_enrollments,
        "monthly_admissions": monthly_admissions,
        "capacity_warnings": capacity_warnings,
        "recent_enrollments": recent_enrollments,
    }


def get_reports(
    conn: sqlite3.Connection,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    batch_utilization = _build_batch_utilization(conn)

    date_clauses: list[str] = []
    date_params: list[Any] = []
    if start_date and start_date.strip():
        date_clauses.append("e.enrollment_date >= ?")
        date_params.append(start_date.strip())
    if end_date and end_date.strip():
        date_clauses.append("e.enrollment_date <= ?")
        date_params.append(end_date.strip())
    where_sql = f"WHERE {' AND '.join(date_clauses)}" if date_clauses else ""

    subject_rows = conn.execute(
        f"""
        SELECT
            e.subject,
            COUNT(*) AS total_enrollments,
            COUNT(CASE WHEN e.status = 'Enrolled' THEN 1 END) AS active_enrollments,
            COALESCE(SUM(e.fee), 0.0) AS total_fee
        FROM enrollments e
        {where_sql}
        GROUP BY e.subject
        ORDER BY e.subject ASC;
        """,
        date_params,
    ).fetchall()

    collected_by_subject_rows = conn.execute(
        f"""
        SELECT
            e.subject,
            COALESCE(SUM(CASE WHEN fp.payment_status IN ('Paid', 'Partial') THEN fp.amount ELSE 0 END), 0.0) AS total_collected
        FROM enrollments e
        LEFT JOIN fee_payments fp ON fp.enrollment_id = e.id
        {where_sql}
        GROUP BY e.subject;
        """,
        date_params,
    ).fetchall()
    collected_map = {
        row["subject"]: round(float(row["total_collected"]), 2)
        for row in collected_by_subject_rows
    }

    subject_summary = [
        {
            "subject": row["subject"],
            "total_enrollments": int(row["total_enrollments"]),
            "active_enrollments": int(row["active_enrollments"]),
            "total_fee": round(float(row["total_fee"]), 2),
            "total_collected": collected_map.get(row["subject"], 0.0),
        }
        for row in subject_rows
    ]

    status_rows = conn.execute(
        f"""
        SELECT
            e.status,
            COUNT(*) AS count,
            COALESCE(SUM(e.fee), 0.0) AS total_fee
        FROM enrollments e
        {where_sql}
        GROUP BY e.status
        ORDER BY count DESC, e.status ASC;
        """,
        date_params,
    ).fetchall()
    total_status_count = sum(int(r["count"]) for r in status_rows)
    status_summary = [
        {
            "status": row["status"],
            "count": int(row["count"]),
            "percentage": round((int(row["count"]) / total_status_count) * 100, 2)
            if total_status_count > 0
            else 0.0,
            "total_fee": round(float(row["total_fee"]), 2),
        }
        for row in status_rows
    ]

    fee_rows = conn.execute(
        f"""
        SELECT
            e.id AS enrollment_id,
            e.student_name,
            e.subject,
            b.batch_name,
            e.status,
            e.fee AS total_fee,
            COALESCE(SUM(CASE WHEN fp.payment_status IN ('Paid', 'Partial') THEN fp.amount ELSE 0 END), 0.0) AS total_paid
        FROM enrollments e
        JOIN batches b ON b.id = e.batch_id
        LEFT JOIN fee_payments fp ON fp.enrollment_id = e.id
        {where_sql}
        GROUP BY e.id
        ORDER BY e.id ASC;
        """,
        date_params,
    ).fetchall()

    fee_summary = []
    for row in fee_rows:
        total_fee = round(float(row["total_fee"]), 2)
        total_paid = round(float(row["total_paid"]), 2)
        balance_due = (
            0.0 if row["status"] == "Dropped" else round(max(total_fee - total_paid, 0.0), 2)
        )
        fee_summary.append(
            {
                "enrollment_id": int(row["enrollment_id"]),
                "student_name": row["student_name"],
                "subject": row["subject"],
                "batch_name": row["batch_name"],
                "status": row["status"],
                "total_fee": total_fee,
                "total_paid": total_paid,
                "balance_due": balance_due,
            }
        )

    return {
        "batch_utilization": batch_utilization,
        "subject_summary": subject_summary,
        "status_summary": status_summary,
        "fee_summary": fee_summary,
    }
