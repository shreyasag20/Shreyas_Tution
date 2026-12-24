"""EDUVANCE Enrollment Form: two-column layout with live batch availability."""

from __future__ import annotations

from datetime import date
import html

import streamlit as st

from frontend.api_client import APIClientError, TuitionAPIClient
from frontend.theme import (
    ACCENT_INDIGO,
    DANGER,
    PRIMARY_NAVY,
    SUCCESS,
    TEXT_MUTED,
    WARNING,
    render_empty_state,
    render_page_header,
)


def render(client: TuitionAPIClient) -> None:
    render_page_header(
        "New Student Enrollment",
        "Register a student with real-time batch seat validation enforced by FastAPI.",
        badge="Admissions",
    )

    try:
        with st.spinner("Loading available batches..."):
            batches = client.list_batches()
    except APIClientError as exc:
        st.error(f"Could not load batches: {exc}")
        return

    if not batches:
        render_empty_state(
            "No batches available",
            "Create at least one batch in Batches before enrolling students.",
            "layers",
        )
        return

    batch_map = {b["id"]: b for b in batches}

    # Live batch availability selector outside form so availability banner updates immediately
    selected_batch_id = st.selectbox(
        "Select Target Batch *",
        [b["id"] for b in batches],
        format_func=lambda bid: (
            f"{batch_map[bid]['batch_name']} — {batch_map[bid]['subject']} "
            f"({batch_map[bid]['available_seats']}/{batch_map[bid]['seat_limit']} seats available)"
        ),
    )
    sel_batch = batch_map[selected_batch_id]
    avail = sel_batch["available_seats"]
    occ = sel_batch["occupancy_percent"]

    if avail == 0:
        avail_color = DANGER
        avail_bg = "#FEF2F2"
        avail_msg = f"Batch Full ({sel_batch['enrolled_count']}/{sel_batch['seat_limit']} seats occupied)"
    elif occ >= 80:
        avail_color = WARNING
        avail_bg = "#FFFBEB"
        avail_msg = f"Limited Availability — {avail} of {sel_batch['seat_limit']} seats remaining ({occ}% full)"
    else:
        avail_color = SUCCESS
        avail_bg = "#ECFDF5"
        avail_msg = f"Seats Available — {avail} of {sel_batch['seat_limit']} seats open ({sel_batch['start_time']})"

    st.markdown(
        f'<div class="saas-card" style="padding:0.85rem 1.15rem;background-color:{avail_bg};border-color:{avail_color};">'
        f'<strong style="color:{PRIMARY_NAVY};">{html.escape(sel_batch["batch_name"])}</strong> '
        f'<span style="color:{TEXT_MUTED};">({html.escape(sel_batch["subject"])})</span> — '
        f'<span style="font-weight:600;color:{avail_color};">{html.escape(avail_msg)}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )

    with st.form("add_enrollment_form", clear_on_submit=False):
        col_left, col_right = st.columns(2, gap="large")

        with col_left:
            st.markdown(
                f'<div style="font-size:0.95rem;font-weight:700;color:{PRIMARY_NAVY};margin-bottom:0.5rem;">'
                f"1. Student & Contact Information</div>",
                unsafe_allow_html=True,
            )
            student_name = st.text_input("Student Full Name *", placeholder="e.g. Ananya Rao")
            phone = st.text_input(
                "Phone Number *",
                placeholder="e.g. 9876543210",
                help="7–15 digits; spaces, hyphens, or leading '+' allowed.",
            )
            email = st.text_input("Email Address", placeholder="e.g. ananya@example.com")
            remarks = st.text_area("Remarks", placeholder="Optional academic or schedule notes...")

        with col_right:
            st.markdown(
                f'<div style="font-size:0.95rem;font-weight:700;color:{ACCENT_INDIGO};margin-bottom:0.5rem;">'
                f"2. Subject, Fee & Status</div>",
                unsafe_allow_html=True,
            )
            subject = st.text_input("Subject *", value=sel_batch["subject"])
            fee = st.number_input("Tuition Fee (₹) *", min_value=0.0, value=4500.0, step=100.0)
            enrollment_date = st.date_input("Enrollment Date *", value=date.today())
            status = st.selectbox("Initial Status *", ["Enrolled", "Completed", "Dropped"])

        submitted = st.form_submit_button("Complete Enrollment", type="primary")
        if submitted:
            if not student_name.strip() or not phone.strip() or not subject.strip():
                st.error("Please fill in all mandatory fields: Student Name, Phone Number, and Subject.")
                return
            payload = {
                "student_name": student_name,
                "phone": phone,
                "email": email or None,
                "subject": subject,
                "batch_id": selected_batch_id,
                "fee": fee,
                "enrollment_date": enrollment_date.isoformat(),
                "status": status,
                "remarks": remarks or None,
            }
            try:
                with st.spinner("Validating seat availability and saving enrollment..."):
                    created = client.create_enrollment(payload)
                st.toast(f"Enrolled {created['student_name']} (#{created['id']})!", icon="✅")
                st.success(
                    f"Enrolled '{created['student_name']}' into {created.get('batch_name', '')} "
                    f"(ID #{created['id']})."
                )
            except APIClientError as exc:
                st.error(f"Enrollment rejected: {exc}")
