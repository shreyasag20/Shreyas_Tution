"""End-to-end tests for all FastAPI REST API endpoints and business rules."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Provide a TestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "api_test.db"
    monkeypatch.setenv("TUITION_DB_PATH", str(db_file))
    with TestClient(app) as test_client:
        yield test_client


def test_docs_and_health(client: TestClient) -> None:
    """Verify /health, /docs (Swagger UI), and /openapi.json are accessible."""
    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == 200
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert openapi.json()["info"]["title"] == "Tuition Class Enrollment Manager API"


def test_batch_crud_and_constraints(client: TestClient) -> None:
    """Verify creating, reading, updating, and deleting batches."""
    # Seeded batches
    resp = client.get("/batches")
    assert resp.status_code == 200
    batches = resp.json()
    assert len(batches) == 3

    # Create new batch
    create_resp = client.post(
        "/batches",
        json={
            "batch_name": "Biology Afternoon D",
            "subject": "Biology",
            "seat_limit": 2,
            "start_time": "02:00 PM",
        },
    )
    assert create_resp.status_code == 201
    new_batch = create_resp.json()
    assert new_batch["seat_limit"] == 2
    assert new_batch["enrolled_count"] == 0
    assert new_batch["available_seats"] == 2

    # Duplicate batch name -> 409 Conflict
    dup_resp = client.post(
        "/batches",
        json={
            "batch_name": "Biology Afternoon D",
            "subject": "Biology",
            "seat_limit": 5,
            "start_time": "03:00 PM",
        },
    )
    assert dup_resp.status_code == 409

    # Invalid seat_limit -> 422
    bad_limit = client.post(
        "/batches",
        json={
            "batch_name": "Zero Batch",
            "subject": "Biology",
            "seat_limit": 0,
            "start_time": "03:00 PM",
        },
    )
    assert bad_limit.status_code == 422

    # Update batch
    upd_resp = client.put(
        f"/batches/{new_batch['id']}",
        json={"seat_limit": 3, "start_time": "02:30 PM"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["seat_limit"] == 3

    # Cannot delete batch that has enrollments (batch 1 is seeded with enrollment)
    del_used = client.delete("/batches/1")
    assert del_used.status_code == 409

    # Delete empty batch succeeds
    del_empty = client.delete(f"/batches/{new_batch['id']}")
    assert del_empty.status_code == 200
    assert client.get(f"/batches/{new_batch['id']}").status_code == 404


def test_seat_limit_enforcement_and_seat_release(client: TestClient) -> None:
    """Verify batch seat limit cannot be exceeded, updates don't double-count, and status release works."""
    # Create a small batch with seat_limit = 2
    batch_resp = client.post(
        "/batches",
        json={
            "batch_name": "CS Micro Batch",
            "subject": "Computer Science",
            "seat_limit": 2,
            "start_time": "06:00 PM",
        },
    )
    assert batch_resp.status_code == 201
    batch_id = batch_resp.json()["id"]

    # Enroll student 1
    s1 = client.post(
        "/enrollments",
        json={
            "student_name": "Karan Mehta",
            "phone": "9800000001",
            "email": "karan@example.com",
            "subject": "Computer Science",
            "batch_id": batch_id,
            "fee": 6000,
            "enrollment_date": "2026-12-20",
            "status": "Enrolled",
        },
    )
    assert s1.status_code == 201
    s1_id = s1.json()["id"]

    # Enroll student 2 (batch now full: 2/2)
    s2 = client.post(
        "/enrollments",
        json={
            "student_name": "Meera Iyer",
            "phone": "9800000002",
            "subject": "Computer Science",
            "batch_id": batch_id,
            "fee": 6000,
            "enrollment_date": "2026-12-20",
            "status": "Enrolled",
        },
    )
    assert s2.status_code == 201
    s2_id = s2.json()["id"]

    # Attempt to enroll student 3 -> HTTP 400
    s3_full = client.post(
        "/enrollments",
        json={
            "student_name": "Vikram Rao",
            "phone": "9800000003",
            "subject": "Computer Science",
            "batch_id": batch_id,
            "fee": 6000,
            "enrollment_date": "2026-12-20",
            "status": "Enrolled",
        },
    )
    assert s3_full.status_code == 400
    assert "full" in s3_full.json()["detail"].lower()

    # Updating student 1 inside the same full batch must NOT double-count
    upd_s1 = client.put(
        f"/enrollments/{s1_id}",
        json={"remarks": "Updated remarks while batch is full", "fee": 6200},
    )
    assert upd_s1.status_code == 200
    assert upd_s1.json()["fee"] == 6200

    # Shrinking seat_limit below current enrolled count (2) -> HTTP 400
    shrink = client.put(f"/batches/{batch_id}", json={"seat_limit": 1})
    assert shrink.status_code == 400

    # Change student 2 status to Completed -> releases 1 seat
    rel = client.patch(
        f"/enrollments/{s2_id}/status",
        json={"status": "Completed"},
    )
    assert rel.status_code == 200
    assert rel.json()["status"] == "Completed"

    # Now student 3 can enroll
    s3_ok = client.post(
        "/enrollments",
        json={
            "student_name": "Vikram Rao",
            "phone": "9800000003",
            "subject": "Computer Science",
            "batch_id": batch_id,
            "fee": 6000,
            "enrollment_date": "2026-12-21",
            "status": "Enrolled",
        },
    )
    assert s3_ok.status_code == 201

    # Re-enrolling student 2 into the now-full batch -> HTTP 400
    re_enroll = client.patch(
        f"/enrollments/{s2_id}/status",
        json={"status": "Enrolled"},
    )
    assert re_enroll.status_code == 400


def test_enrollment_search_filter_and_delete(client: TestClient) -> None:
    """Verify search by student name, filtering by subject/batch/status, and deletion."""
    # Search by name, phone, email, and subject
    search_resp = client.get("/enrollments", params={"search": "aarav"})
    assert search_resp.status_code == 200
    results = search_resp.json()
    assert len(results) == 1
    assert results[0]["student_name"] == "Aarav Sharma"

    assert len(client.get("/enrollments", params={"search": "9876501234"}).json()) == 1
    assert len(client.get("/enrollments", params={"search": "rohan.verma@"}).json()) == 1
    assert len(client.get("/enrollments", params={"search": "physics"}).json()) == 1

    # Filter by subject and status
    filter_resp = client.get(
        "/enrollments",
        params={"subject": "Mathematics", "status": "Dropped"},
    )
    assert filter_resp.status_code == 200
    dropped = filter_resp.json()
    assert len(dropped) == 1
    assert dropped[0]["student_name"] == "Sneha Nair"

    # Filter by batch_id
    batch_filter = client.get("/enrollments", params={"batch_id": 2})
    assert batch_filter.status_code == 200
    assert len(batch_filter.json()) == 1
    assert batch_filter.json()[0]["student_name"] == "Diya Patel"

    # Get by ID & 404
    assert client.get("/enrollments/1").status_code == 200
    assert client.get("/enrollments/9999").status_code == 404

    # Negative fee validation -> 422
    bad_fee = client.post(
        "/enrollments",
        json={
            "student_name": "Bad Fee",
            "phone": "9800000010",
            "subject": "Mathematics",
            "batch_id": 1,
            "fee": -100,
            "enrollment_date": "2026-12-22",
        },
    )
    assert bad_fee.status_code == 422

    # Delete enrollment
    del_resp = client.delete("/enrollments/4")
    assert del_resp.status_code == 200
    assert client.get("/enrollments/4").status_code == 404


def test_fee_payments_crud(client: TestClient) -> None:
    """Verify creating, listing, filtering, updating, and deleting fee payments."""
    # List seeded payments
    all_payments = client.get("/payments")
    assert all_payments.status_code == 200
    assert len(all_payments.json()) == 4

    # Create payment for enrollment 2
    create_resp = client.post(
        "/payments",
        json={
            "enrollment_id": 2,
            "amount": 2500.0,
            "payment_date": "2026-12-22",
            "payment_status": "Paid",
        },
    )
    assert create_resp.status_code == 201
    payment_id = create_resp.json()["id"]

    # Nonexistent enrollment -> 404
    missing_enr = client.post(
        "/payments",
        json={
            "enrollment_id": 9999,
            "amount": 1000.0,
            "payment_date": "2026-12-22",
            "payment_status": "Paid",
        },
    )
    assert missing_enr.status_code == 404

    # Filter by enrollment_id
    filtered = client.get("/payments", params={"enrollment_id": 2})
    assert filtered.status_code == 200
    assert len(filtered.json()) == 2

    # Update payment
    upd = client.put(
        f"/payments/{payment_id}",
        json={"amount": 2000.0, "payment_status": "Partial"},
    )
    assert upd.status_code == 200
    assert upd.json()["amount"] == 2000.0
    assert upd.json()["payment_status"] == "Partial"

    # Delete payment
    assert client.delete(f"/payments/{payment_id}").status_code == 200
    assert client.get(f"/payments/{payment_id}").status_code == 404


def test_dashboard_stats_and_reports(client: TestClient) -> None:
    """Verify dashboard statistics and analytical reports."""
    stats_resp = client.get("/dashboard/stats")
    assert stats_resp.status_code == 200
    stats = stats_resp.json()
    assert stats["total_enrollments"] == 4
    assert stats["enrolled_count"] == 2
    assert stats["completed_count"] == 1
    assert stats["dropped_count"] == 1
    assert stats["total_batches"] == 3
    assert stats["total_seat_capacity"] == 60
    assert stats["total_available_seats"] == 58
    # Expected fees (non-dropped: 4500 + 5000 + 4000 = 13500)
    assert stats["total_expected_fees"] == 13500.0
    # Collected (Paid + Partial: 4500 + 2500 + 4000 = 11000)
    assert stats["total_collected_fees"] == 11000.0
    assert stats["total_refunded_fees"] == 1500.0
    assert stats["total_pending_fees"] == 2500.0

    reports_resp = client.get("/reports")
    assert reports_resp.status_code == 200
    reports = reports_resp.json()
    assert len(reports["batch_utilization"]) == 3
    assert len(reports["subject_summary"]) == 3
    assert len(reports["fee_summary"]) == 4


def test_dashboard_updates_dynamically_with_db_changes(client: TestClient) -> None:
    """Verify dashboard KPIs, charts data, and warnings update after add, edit, and delete."""
    # Create a batch with seat_limit=2 so adding 2 students triggers a Full warning
    batch = client.post(
        "/batches",
        json={
            "batch_name": "History Evening",
            "subject": "History",
            "seat_limit": 2,
            "start_time": "07:00 PM",
        },
    ).json()

    # Add two enrollments in 2027-01
    e1 = client.post(
        "/enrollments",
        json={
            "student_name": "Kabir Sen",
            "phone": "9811111111",
            "subject": "History",
            "batch_id": batch["id"],
            "fee": 3000.0,
            "enrollment_date": "2027-01-05",
            "status": "Enrolled",
        },
    ).json()
    e2 = client.post(
        "/enrollments",
        json={
            "student_name": "Nisha Roy",
            "phone": "9822222222",
            "subject": "History",
            "batch_id": batch["id"],
            "fee": 3000.0,
            "enrollment_date": "2027-01-12",
            "status": "Enrolled",
        },
    ).json()

    # Record a fee payment for Kabir
    client.post(
        "/payments",
        json={
            "enrollment_id": e1["id"],
            "amount": 3000.0,
            "payment_date": "2027-01-05",
            "payment_status": "Paid",
        },
    )

    stats = client.get("/dashboard/stats").json()
    assert stats["total_enrollments"] == 6
    assert stats["enrolled_count"] == 4
    assert stats["total_collected_fees"] == 14000.0

    # Verify subject_enrollments & monthly_admissions
    subj_map = {s["subject"]: s for s in stats["subject_enrollments"]}
    assert subj_map["History"]["total_enrollments"] == 2
    assert subj_map["History"]["enrolled_count"] == 2

    month_map = {m["month"]: m["admissions"] for m in stats["monthly_admissions"]}
    assert month_map["2027-01"] == 2

    # Verify Full capacity warning for History Evening
    warning_map = {w["batch_name"]: w for w in stats["capacity_warnings"]}
    assert "History Evening" in warning_map
    assert warning_map["History Evening"]["severity"] == "Full"

    # Verify latest registration appears first
    assert stats["recent_enrollments"][0]["student_name"] == "Nisha Roy"

    # Update Nisha to Completed -> releases seat & clears Full warning
    client.patch(f"/enrollments/{e2['id']}/status", json={"status": "Completed"})
    stats_after_edit = client.get("/dashboard/stats").json()
    assert stats_after_edit["enrolled_count"] == 3
    assert stats_after_edit["completed_count"] == 2
    assert all(w["batch_name"] != "History Evening" for w in stats_after_edit["capacity_warnings"])

    # Delete Kabir -> updates total_enrollments, monthly_admissions, and collected fees
    client.delete(f"/enrollments/{e1['id']}")
    stats_after_del = client.get("/dashboard/stats").json()
    assert stats_after_del["total_enrollments"] == 5
    assert stats_after_del["total_collected_fees"] == 11000.0
    month_map_del = {m["month"]: m["admissions"] for m in stats_after_del["monthly_admissions"]}
    assert month_map_del["2027-01"] == 1


def test_validation_sorting_duplicate_and_occupancy(client: TestClient) -> None:
    """Verify phone/email/empty validation, duplicate enrollment prevention, sorting, and occupancy_percent."""
    # Empty mandatory fields -> 422
    empty_resp = client.post(
        "/enrollments",
        json={
            "student_name": "   ",
            "phone": "9876543210",
            "subject": "Mathematics",
            "batch_id": 1,
            "fee": 4500.0,
            "enrollment_date": "2026-12-24",
        },
    )
    assert empty_resp.status_code == 422

    # Invalid phone -> 422
    bad_phone = client.post(
        "/enrollments",
        json={
            "student_name": "Valid Name",
            "phone": "abc-1234",
            "subject": "Mathematics",
            "batch_id": 1,
            "fee": 4500.0,
            "enrollment_date": "2026-12-24",
        },
    )
    assert bad_phone.status_code == 422

    # Invalid email -> 422
    bad_email = client.post(
        "/enrollments",
        json={
            "student_name": "Valid Name",
            "phone": "9876543210",
            "email": "not-an-email",
            "subject": "Mathematics",
            "batch_id": 1,
            "fee": 4500.0,
            "enrollment_date": "2026-12-24",
        },
    )
    assert bad_email.status_code == 422

    # Duplicate active enrollment (Aarav Sharma, 9876543210, batch 1 is seeded) -> 409
    dup_enr = client.post(
        "/enrollments",
        json={
            "student_name": "Aarav Sharma",
            "phone": "9876543210",
            "subject": "Mathematics",
            "batch_id": 1,
            "fee": 4500.0,
            "enrollment_date": "2026-12-24",
            "status": "Enrolled",
        },
    )
    assert dup_enr.status_code == 409

    # Sorting by student_name ascending
    sorted_resp = client.get(
        "/enrollments", params={"sort_by": "student_name", "sort_order": "asc"}
    )
    assert sorted_resp.status_code == 200
    names = [e["student_name"] for e in sorted_resp.json()]
    assert names == sorted(names, key=str.lower)

    # Batch occupancy_percent present and accurate
    batches = client.get("/batches").json()
    b1 = next(b for b in batches if b["id"] == 1)
    assert b1["occupancy_percent"] == round((b1["enrolled_count"] / b1["seat_limit"]) * 100, 2)

    # Partial payment balance calculation in reports
    reports = client.get("/reports").json()
    diya_fee = next(f for f in reports["fee_summary"] if f["student_name"] == "Diya Patel")
    assert diya_fee["total_fee"] == 5000.0
    assert diya_fee["total_paid"] == 2500.0
    assert diya_fee["balance_due"] == 2500.0


def test_reports_date_filter_status_summary_and_csv_export(client: TestClient) -> None:
    """Verify date-filtered reports, student status summary, and all/filtered CSV exports."""
    # Status summary in unfiltered reports (seeded: 2 Enrolled, 1 Completed, 1 Dropped)
    reports_all = client.get("/reports").json()
    status_map = {s["status"]: s for s in reports_all["status_summary"]}
    assert status_map["Enrolled"]["count"] == 2
    assert status_map["Completed"]["count"] == 1
    assert status_map["Dropped"]["count"] == 1
    assert status_map["Enrolled"]["percentage"] == 50.0

    # Date-filtered reports (seeded 2026-12-01..2026-12-31 excludes Rohan 2026-11-15)
    reports_dec = client.get(
        "/reports", params={"start_date": "2026-12-01", "end_date": "2026-12-31"}
    ).json()
    assert len(reports_dec["fee_summary"]) == 3
    dec_status = {s["status"]: s["count"] for s in reports_dec["status_summary"]}
    assert "Completed" not in dec_status
    assert dec_status["Enrolled"] == 2

    # Export all enrollments to CSV
    csv_all = client.get("/enrollments/export/csv")
    assert csv_all.status_code == 200
    assert "text/csv" in csv_all.headers["content-type"]
    lines_all = [line for line in csv_all.text.strip().splitlines() if line]
    assert len(lines_all) == 5  # 1 header + 4 seeded students

    # Export filtered enrollments to CSV (status=Enrolled)
    csv_filtered = client.get("/enrollments/export/csv", params={"status": "Enrolled"})
    assert csv_filtered.status_code == 200
    lines_filt = [line for line in csv_filtered.text.strip().splitlines() if line]
    assert len(lines_filt) == 3  # 1 header + 2 Enrolled students
    assert "Aarav Sharma" in csv_filtered.text
    assert "Diya Patel" in csv_filtered.text
    assert "Sneha Nair" not in csv_filtered.text
