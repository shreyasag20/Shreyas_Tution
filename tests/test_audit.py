"""Final audit tests: concurrent seat-limit enforcement and frontend-API integration."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from frontend.api_client import APIClientError, TuitionAPIClient


def test_concurrent_enrollments_cannot_exceed_seat_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Launch concurrent enrollment requests against a 1-seat batch; only 1 may succeed."""
    db_file = tmp_path / "concurrent_audit.db"
    monkeypatch.setenv("TUITION_DB_PATH", str(db_file))

    with TestClient(app) as client:
        batch = client.post(
            "/batches",
            json={
                "batch_name": "Concurrency Test Batch",
                "subject": "Physics",
                "seat_limit": 1,
                "start_time": "08:30 PM",
            },
        ).json()
        batch_id = batch["id"]

        def attempt_enroll(idx: int) -> int:
            resp = client.post(
                "/enrollments",
                json={
                    "student_name": f"Concurrent Student {idx}",
                    "phone": f"980000010{idx}",
                    "subject": "Physics",
                    "batch_id": batch_id,
                    "fee": 5000.0,
                    "enrollment_date": "2026-12-24",
                    "status": "Enrolled",
                },
            )
            return resp.status_code

        with ThreadPoolExecutor(max_workers=5) as pool:
            statuses = list(pool.map(attempt_enroll, range(5)))

        assert statuses.count(201) == 1
        assert statuses.count(400) == 4

        final_batch = client.get(f"/batches/{batch_id}").json()
        assert final_batch["enrolled_count"] == 1
        assert final_batch["available_seats"] == 0


def test_frontend_has_no_direct_sqlite_access() -> None:
    """Ensure no frontend Python file imports or references sqlite3."""
    frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
    for py_file in frontend_dir.rglob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        assert "sqlite3" not in content, f"Direct sqlite3 reference found in {py_file}"


def test_frontend_api_client_integration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify TuitionAPIClient works end-to-end against FastAPI TestClient transport."""
    db_file = tmp_path / "client_integration.db"
    monkeypatch.setenv("TUITION_DB_PATH", str(db_file))

    with TestClient(app) as tc:
        api = TuitionAPIClient("http://testserver")

        def _tc_request(method: str, path: str, *, params=None, json=None):
            cleaned_params = (
                {k: v for k, v in params.items() if v is not None and v != ""}
                if params
                else None
            )
            resp = tc.request(method, path, params=cleaned_params, json=json)
            if resp.status_code >= 400:
                raise APIClientError(
                    api._extract_error_detail(resp), status_code=resp.status_code
                )
            return resp.json() if resp.content else None

        monkeypatch.setattr(api, "_request", _tc_request)

        assert api.health_check()["status"] == "ok"
        batches = api.list_batches()
        assert len(batches) == 3

        created = api.create_enrollment(
            {
                "student_name": "Integration Student",
                "phone": "9876500099",
                "email": "integration@example.com",
                "subject": "Mathematics",
                "batch_id": batches[0]["id"],
                "fee": 4500.0,
                "enrollment_date": "2026-12-24",
                "status": "Enrolled",
            }
        )
        assert created["student_name"] == "Integration Student"
        stats = api.get_dashboard_stats()
        assert stats["total_enrollments"] == 5
