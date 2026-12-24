"""SQLite database configuration, schema initialization, and connection management."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "tuition_manager.db"


def get_db_path() -> Path:
    """Return the configured SQLite database file path."""
    env_path = os.getenv("TUITION_DB_PATH")
    return Path(env_path) if env_path else DEFAULT_DB_PATH


def create_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Create a SQLite connection with Row factory and foreign keys enabled."""
    target_path = Path(db_path) if db_path is not None else get_db_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(target_path), timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 10000;")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def get_db_connection(
    db_path: Path | str | None = None,
) -> Generator[sqlite3.Connection, None, None]:
    """Context manager yielding a managed SQLite connection."""
    conn = create_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_db() -> Generator[sqlite3.Connection, None, None]:
    """FastAPI dependency that provides a per-request SQLite connection."""
    with get_db_connection() as conn:
        yield conn


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_name TEXT NOT NULL UNIQUE,
    subject TEXT NOT NULL,
    seat_limit INTEGER NOT NULL CHECK (seat_limit > 0),
    start_time TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS enrollments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT,
    subject TEXT NOT NULL,
    batch_id INTEGER NOT NULL,
    fee REAL NOT NULL CHECK (fee >= 0),
    enrollment_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Enrolled'
        CHECK (status IN ('Enrolled', 'Completed', 'Dropped')),
    remarks TEXT,
    FOREIGN KEY (batch_id) REFERENCES batches(id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

CREATE TABLE IF NOT EXISTS fee_payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    enrollment_id INTEGER NOT NULL,
    amount REAL NOT NULL CHECK (amount > 0),
    payment_date TEXT NOT NULL,
    payment_status TEXT NOT NULL
        CHECK (payment_status IN ('Paid', 'Pending', 'Partial', 'Refunded')),
    FOREIGN KEY (enrollment_id) REFERENCES enrollments(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);
"""


def _seed_sample_data(conn: sqlite3.Connection) -> None:
    """Insert demonstration records if the database is empty."""
    existing_batches = conn.execute("SELECT COUNT(*) FROM batches;").fetchone()[0]
    if existing_batches > 0:
        return

    batches = [
        ("Math Morning A", "Mathematics", 25, "08:00 AM"),
        ("Physics Evening B", "Physics", 20, "05:30 PM"),
        ("Chemistry Weekend C", "Chemistry", 15, "10:00 AM"),
    ]
    conn.executemany(
        """
        INSERT INTO batches (batch_name, subject, seat_limit, start_time)
        VALUES (?, ?, ?, ?);
        """,
        batches,
    )

    enrollments = [
        (
            "Aarav Sharma",
            "9876543210",
            "aarav.sharma@example.com",
            "Mathematics",
            1,
            4500.0,
            "2026-12-01",
            "Enrolled",
            "Regular morning batch student",
        ),
        (
            "Diya Patel",
            "9876501234",
            "diya.patel@example.com",
            "Physics",
            2,
            5000.0,
            "2026-12-03",
            "Enrolled",
            "Needs extra numerical practice",
        ),
        (
            "Rohan Verma",
            "9811223344",
            "rohan.verma@example.com",
            "Chemistry",
            3,
            4000.0,
            "2026-11-15",
            "Completed",
            "Completed organic chemistry module",
        ),
        (
            "Sneha Nair",
            "9822334455",
            "sneha.nair@example.com",
            "Mathematics",
            1,
            4500.0,
            "2026-12-05",
            "Dropped",
            "Relocated to another city",
        ),
    ]
    conn.executemany(
        """
        INSERT INTO enrollments (
            student_name, phone, email, subject, batch_id,
            fee, enrollment_date, status, remarks
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        enrollments,
    )

    fee_payments = [
        (1, 4500.0, "2026-12-01", "Paid"),
        (2, 2500.0, "2026-12-03", "Partial"),
        (3, 4000.0, "2026-11-15", "Paid"),
        (4, 1500.0, "2026-12-05", "Refunded"),
    ]
    conn.executemany(
        """
        INSERT INTO fee_payments (enrollment_id, amount, payment_date, payment_status)
        VALUES (?, ?, ?, ?);
        """,
        fee_payments,
    )


def init_db(db_path: Path | str | None = None, seed: bool = True) -> Path:
    """Create tables and optionally seed sample data. Returns the DB file path."""
    target_path = Path(db_path) if db_path is not None else get_db_path()
    with get_db_connection(target_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.execute("PRAGMA foreign_keys = ON;")
        if seed:
            _seed_sample_data(conn)
    return target_path
