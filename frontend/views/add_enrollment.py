"""Add Enrollment view: register a new student via FastAPI."""

from __future__ import annotations

from datetime import date

import streamlit as st

from frontend.api_client import APIClientError, TuitionAPIClient
from frontend.theme import render_page_header


def render(client: TuitionAPIClient) -> None:
    render_page_header(
        "Add New Enrollment",
        "Register a student into an available tuition batch. Seat limits are enforced by the backend.",
    )

    try:
        with st.spinner("Loading available batches..."):
            batches = client.list_batches()
    except APIClientError as exc:
        st.error(f"Could not load batches: {exc}")
        return

    if not batches:
        st.warning("No batches exist yet. Please create a batch first in Batch Management.")
        return

    batch_map = {b["id"]: b for b in batches}

    with st.form("add_enrollment_form", clear_on_submit=False):
        c1, c2 = st.columns(2, gap="large")
        with c1:
            student_name = st.text_input("Student Full Name *", placeholder="e.g. Ananya Rao")
            phone = st.text_input("Phone Number *", placeholder="e.g. 9876543210")
            email = st.text_input("Email Address", placeholder="e.g. ananya@example.com")
            subject = st.text_input("Subject *", placeholder="e.g. Mathematics")
        with c2:
            batch_id = st.selectbox(
                "Select Batch *",
                [b["id"] for b in batches],
                format_func=lambda bid: (
                    f"{batch_map[bid]['batch_name']} — {batch_map[bid]['subject']} "
                    f"({batch_map[bid]['available_seats']}/{batch_map[bid]['seat_limit']} seats free)"
                ),
            )
            fee = st.number_input("Tuition Fee (₹) *", min_value=0.0, value=4500.0, step=100.0)
            enrollment_date = st.date_input("Enrollment Date *", value=date.today())
            status = st.selectbox("Initial Status *", ["Enrolled", "Completed", "Dropped"])

        remarks = st.text_area("Remarks", placeholder="Optional notes about the student or batch...")
        submitted = st.form_submit_button("Enroll Student", type="primary")

        if submitted:
            payload = {
                "student_name": student_name,
                "phone": phone,
                "email": email or None,
                "subject": subject,
                "batch_id": batch_id,
                "fee": fee,
                "enrollment_date": enrollment_date.isoformat(),
                "status": status,
                "remarks": remarks or None,
            }
            try:
                with st.spinner("Submitting enrollment..."):
                    created = client.create_enrollment(payload)
                st.success(
                    f"Student '{created['student_name']}' enrolled successfully "
                    f"(Enrollment ID #{created['id']})."
                )
            except APIClientError as exc:
                st.error(f"Enrollment failed: {exc}")
