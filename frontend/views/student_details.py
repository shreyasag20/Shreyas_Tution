"""Student Details page: complete profile, batch info, fee balance, and payment history."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from frontend.api_client import APIClientError, TuitionAPIClient
from frontend.theme import render_kpi_card, render_page_header, render_status_badge


def render(client: TuitionAPIClient) -> None:
    render_page_header(
        "Student Details",
        "Inspect complete student profile, batch assignment, fee balance, and payment history.",
    )

    nav_col1, nav_col2, _ = st.columns([1.5, 1.7, 2.3])
    with nav_col1:
        if st.button("← Back to Students", width="stretch"):
            st.session_state["sub_page"] = None
            st.session_state["pending_nav_page"] = "Students"
            st.rerun()
    with nav_col2:
        if st.button("💳 Go to Fee Management", width="stretch"):
            st.session_state["sub_page"] = None
            st.session_state["pending_nav_page"] = "Fee Management"
            st.rerun()

    try:
        with st.spinner("Loading student directory..."):
            enrollments = client.list_enrollments()
    except APIClientError as exc:
        st.error(f"Could not load students: {exc}")
        return

    if not enrollments:
        st.info("No students are enrolled yet. Use 'Add Enrollment' to register a student.")
        return

    options = {
        f"#{e['id']} — {e['student_name']} ({e['subject']} · {e['status']})": e["id"]
        for e in enrollments
    }
    labels = list(options.keys())

    default_idx = 0
    target_id = st.session_state.get("selected_enrollment_id")
    if target_id is not None:
        for idx, lbl in enumerate(labels):
            if options[lbl] == target_id:
                default_idx = idx
                break

    selected_label = st.selectbox("Select Student", labels, index=default_idx)
    enrollment_id = options[selected_label]
    st.session_state["selected_enrollment_id"] = enrollment_id

    try:
        with st.spinner("Loading student profile and payment history..."):
            student = client.get_enrollment(enrollment_id)
            payments = client.list_payments(enrollment_id=enrollment_id)
    except APIClientError as exc:
        st.error(f"Failed to load student details: {exc}")
        return

    total_fee = float(student["fee"])
    paid_amount = sum(
        float(p["amount"])
        for p in payments
        if p["payment_status"] in ("Paid", "Partial")
    )
    refunded_amount = sum(
        float(p["amount"]) for p in payments if p["payment_status"] == "Refunded"
    )
    balance_due = 0.0 if student["status"] == "Dropped" else max(total_fee - paid_amount, 0.0)

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card("Total Course Fee", f"₹{total_fee:,.2f}", student["subject"])
    with k2:
        render_kpi_card(
            "Amount Paid",
            f"₹{paid_amount:,.2f}",
            f"Refunded: ₹{refunded_amount:,.2f}",
        )
    with k3:
        render_kpi_card(
            "Remaining Balance",
            f"₹{balance_due:,.2f}",
            "Waived (Dropped)" if student["status"] == "Dropped" else "Due amount",
        )

    st.markdown(
        f"""
        <div class="saas-card">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.75rem;">
                <div>
                    <strong style="font-size:1.15rem;">{html.escape(student['student_name'])}</strong>
                    <span style="color:#64748B;"> · Enrollment #{student['id']}</span>
                </div>
                <div>{render_status_badge(student['status'])}</div>
            </div>
            <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:0.85rem;font-size:0.9rem;color:#334155;">
                <div><strong>Phone:</strong><br>{html.escape(student['phone'])}</div>
                <div><strong>Email:</strong><br>{html.escape(student.get('email') or '—')}</div>
                <div><strong>Subject:</strong><br>{html.escape(student['subject'])}</div>
                <div><strong>Assigned Batch:</strong><br>{html.escape(student.get('batch_name') or '')} (ID #{student['batch_id']})</div>
                <div><strong>Enrollment Date:</strong><br>{html.escape(student['enrollment_date'])}</div>
                <div><strong>Remarks:</strong><br>{html.escape(student.get('remarks') or '—')}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-title">Payment History</div>', unsafe_allow_html=True)
    if not payments:
        st.info("No fee payments recorded for this student yet.")
    else:
        df = pd.DataFrame(payments)
        st.dataframe(
            df[["id", "amount", "payment_date", "payment_status"]].rename(
                columns={
                    "id": "Payment ID",
                    "amount": "Amount (₹)",
                    "payment_date": "Payment Date",
                    "payment_status": "Status",
                }
            ),
            width="stretch",
            hide_index=True,
        )
