"""Tests for SQLite database schema, constraints, seeding, and FastAPI startup."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.database import get_db_connection, init_db
from backend.main import app


@pytest.fixture()
def temp_db(tmp_path: Path) -> Path:
    """Provide an isolated temporary SQLite database path."""
    db_file = tmp_path / "test_tuition.db"
    init_db(db_path=db_file, seed=True)
    return db_file


def test_tables_created_and_seeded(temp_db: Path) -> None:
    """Verify all three tables exist and contain seeded sample records."""
    assert temp_db.exists()
    with get_db_connection(temp_db) as conn:
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table';"
            ).fetchall()
        }
        assert {"batches", "enrollments", "fee_payments"}.issubset(tables)

        batch_count = conn.execute("SELECT COUNT(*) FROM batches;").fetchone()[0]
        enrollment_count = conn.execute(
            "SELECT COUNT(*) FROM enrollments;"
        ).fetchone()[0]
        payment_count = conn.execute("SELECT COUNT(*) FROM fee_payments;").fetchone()[
            0
        ]

        assert batch_count == 3
        assert enrollment_count == 4
        assert payment_count == 4


def test_init_db_is_idempotent(temp_db: Path) -> None:
    """Calling init_db repeatedly should not duplicate sample records."""
    init_db(db_path=temp_db, seed=True)
    with get_db_connection(temp_db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM batches;").fetchone()[0] == 3
        assert conn.execute("SELECT COUNT(*) FROM enrollments;").fetchone()[0] == 4
        assert conn.execute("SELECT COUNT(*) FROM fee_payments;").fetchone()[0] == 4


def test_foreign_keys_enabled_and_enforced(temp_db: Path) -> None:
    """Verify PRAGMA foreign_keys is ON and invalid foreign keys are rejected."""
    with get_db_connection(temp_db) as conn:
        fk_status = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        assert fk_status == 1

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO enrollments (
                    student_name, phone, email, subject, batch_id,
                    fee, enrollment_date, status, remarks
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    "Invalid Batch Student",
                    "9999999999",
                    "bad@example.com",
                    "Mathematics",
                    999,
                    3000.0,
                    "2026-12-10",
                    "Enrolled",
                    None,
                ),
            )

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO fee_payments (enrollment_id, amount, payment_date, payment_status)
                VALUES (?, ?, ?, ?);
                """,
                (999, 1000.0, "2026-12-10", "Paid"),
            )


def test_negative_fee_and_invalid_payment_amount_rejected(temp_db: Path) -> None:
    """Verify negative enrollment fee and non-positive payment amount fail CHECK."""
    with get_db_connection(temp_db) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO enrollments (
                    student_name, phone, email, subject, batch_id,
                    fee, enrollment_date, status, remarks
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    "Negative Fee Student",
                    "9999988888",
                    "neg@example.com",
                    "Mathematics",
                    1,
                    -500.0,
                    "2026-12-10",
                    "Enrolled",
                    None,
                ),
            )

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO fee_payments (enrollment_id, amount, payment_date, payment_status)
                VALUES (?, ?, ?, ?);
                """,
                (1, -100.0, "2026-12-10", "Paid"),
            )

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO fee_payments (enrollment_id, amount, payment_date, payment_status)
                VALUES (?, ?, ?, ?);
                """,
                (1, 0.0, "2026-12-10", "Paid"),
            )


def test_invalid_seat_limit_rejected(temp_db: Path) -> None:
    """Verify zero or negative seat_limit fails CHECK constraint."""
    with get_db_connection(temp_db) as conn:
        for bad_limit in (0, -5):
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(
                    """
                    INSERT INTO batches (batch_name, subject, seat_limit, start_time)
                    VALUES (?, ?, ?, ?);
                    """,
                    (f"Bad Batch {bad_limit}", "Biology", bad_limit, "04:00 PM"),
                )


def test_invalid_enrollment_status_rejected(temp_db: Path) -> None:
    """Verify enrollment status outside Enrolled/Completed/Dropped is rejected."""
    with get_db_connection(temp_db) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO enrollments (
                    student_name, phone, email, subject, batch_id,
                    fee, enrollment_date, status, remarks
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    "Bad Status Student",
                    "9999977777",
                    "status@example.com",
                    "Mathematics",
                    1,
                    3000.0,
                    "2026-12-10",
                    "Paused",
                    None,
                ),
            )


def test_fastapi_startup_creates_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify FastAPI lifespan automatically initializes the database on startup."""
    startup_db = tmp_path / "startup.db"
    monkeypatch.setenv("TUITION_DB_PATH", str(startup_db))

    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    assert startup_db.exists()
    with get_db_connection(startup_db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM batches;").fetchone()[0] == 3
