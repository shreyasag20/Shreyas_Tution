"""Student Enrollments view: search, filter, update, status change, and delete."""

from __future__ import annotations

from datetime import date
import html

import pandas as pd
import streamlit as st

from frontend.api_client import APIClientError, TuitionAPIClient
from frontend.theme import render_page_header, render_status_badge

STATUS_OPTIONS = ["Enrolled", "Completed", "Dropped"]


def render(client: TuitionAPIClient) -> None:
    render_page_header(
        "Student Enrollments",
        "Search, filter, edit student records, update enrollment statuses, or remove enrollments.",
    )

    try:
        with st.spinner("Loading batches and enrollments..."):
            batches = client.list_batches()
    except APIClientError as exc:
        st.error(f"Could not load batches: {exc}")
        return

    batch_map = {b["id"]: b for b in batches}
    subjects = sorted({b["subject"] for b in batches})

    # Search, Filter & Sort Bar
    prefill_search = st.session_state.pop("students_prefill_search", "")
    with st.container():
        f1, f2, f3, f4, f5, f6 = st.columns([1.8, 1.1, 1.3, 1.0, 1.1, 0.9])
        with f1:
            search_query = st.text_input(
                "Search (name, phone, email, subject)",
                value=prefill_search,
                placeholder="Search any key field...",
            )
        with f2:
            subject_filter = st.selectbox("Subject", ["All"] + subjects)
        with f3:
            batch_labels = ["All"] + [
                f"{b['batch_name']} (ID {b['id']})" for b in batches
            ]
            batch_filter_label = st.selectbox("Batch", batch_labels)
        with f4:
            status_filter = st.selectbox("Status", ["All"] + STATUS_OPTIONS)
        with f5:
            sort_by_label = st.selectbox(
                "Sort By",
                ["ID", "Student Name", "Subject", "Fee", "Enrollment Date", "Status"],
            )
        with f6:
            sort_order_label = st.selectbox("Order", ["Desc", "Asc"])

    sort_map = {
        "ID": "id",
        "Student Name": "student_name",
        "Subject": "subject",
        "Fee": "fee",
        "Enrollment Date": "enrollment_date",
        "Status": "status",
    }

    selected_batch_id = None
    if batch_filter_label != "All":
        selected_batch_id = int(batch_filter_label.split("ID ")[1].rstrip(")"))

    # Optional Date-Based Filtering
    d1, d2, d3 = st.columns([1.2, 1.2, 1.2])
    with d1:
        use_date_filter = st.checkbox("Filter by enrollment date range", value=False)
    start_date_str = None
    end_date_str = None
    if use_date_filter:
        with d2:
            start_date_val = st.date_input("From Date", value=date(2026, 1, 1))
            start_date_str = start_date_val.isoformat()
        with d3:
            end_date_val = st.date_input("To Date", value=date.today())
            end_date_str = end_date_val.isoformat()

    try:
        with st.spinner("Fetching enrollments..."):
            enrollments = client.list_enrollments(
                search=search_query or None,
                subject=None if subject_filter == "All" else subject_filter,
                batch_id=selected_batch_id,
                status=None if status_filter == "All" else status_filter,
                start_date=start_date_str,
                end_date=end_date_str,
                sort_by=sort_map[sort_by_label],
                sort_order=sort_order_label.lower(),
            )
    except APIClientError as exc:
        st.error(f"Failed to fetch enrollments: {exc}")
        return

    # CSV Export Bar (All vs Filtered)
    exp1, exp2, exp3 = st.columns([1.5, 1.5, 2.0])
    with exp1:
        try:
            all_csv = client.export_enrollments_csv()
            st.download_button(
                "⬇️ Export All (CSV)",
                data=all_csv,
                file_name="all_student_enrollments.csv",
                mime="text/csv",
                width="stretch",
            )
        except APIClientError as exc:
            st.error(f"Export error: {exc}")
    with exp2:
        try:
            filtered_csv = client.export_enrollments_csv(
                search=search_query or None,
                subject=None if subject_filter == "All" else subject_filter,
                batch_id=selected_batch_id,
                status=None if status_filter == "All" else status_filter,
                start_date=start_date_str,
                end_date=end_date_str,
                sort_by=sort_map[sort_by_label],
                sort_order=sort_order_label.lower(),
            )
            st.download_button(
                "⬇️ Export Filtered (CSV)",
                data=filtered_csv,
                file_name="filtered_student_enrollments.csv",
                mime="text/csv",
                width="stretch",
            )
        except APIClientError as exc:
            st.error(f"Export error: {exc}")
    with exp3:
        st.write("")
        st.caption(f"Showing {len(enrollments)} enrollment(s)")

    if not enrollments:
        st.info("No enrollments match the current search, date range, or filter criteria.")
        return

    df = pd.DataFrame(enrollments)
    display_cols = [
        "id",
        "student_name",
        "phone",
        "email",
        "subject",
        "batch_name",
        "fee",
        "enrollment_date",
        "status",
        "remarks",
    ]
    st.dataframe(
        df[display_cols].rename(
            columns={
                "id": "ID",
                "student_name": "Student Name",
                "phone": "Phone",
                "email": "Email",
                "subject": "Subject",
                "batch_name": "Batch",
                "fee": "Fee (₹)",
                "enrollment_date": "Enrolled On",
                "status": "Status",
                "remarks": "Remarks",
            }
        ),
        width="stretch",
        hide_index=True,
    )

    st.divider()
    st.markdown('<div class="section-title">Manage Selected Enrollment</div>', unsafe_allow_html=True)

    options = {
        f"#{e['id']} — {e['student_name']} ({e['subject']} · {e['status']})": e
        for e in enrollments
    }
    selected_label = st.selectbox("Select enrollment to manage", list(options.keys()))
    selected = options[selected_label]

    if st.button("🪪 View Full Student Profile", type="secondary"):
        st.session_state["selected_enrollment_id"] = selected["id"]
        st.session_state["sub_page"] = "Student Details"
        st.rerun()

    # Detailed Student Profile & Fee Summary Card
    try:
        student_payments = client.list_payments(enrollment_id=selected["id"])
    except APIClientError:
        student_payments = []

    paid_total = sum(
        p["amount"] for p in student_payments if p["payment_status"] in ("Paid", "Partial")
    )
    balance_due = (
        0.0 if selected["status"] == "Dropped" else max(selected["fee"] - paid_total, 0.0)
    )

    st.markdown(
        f"""
        <div class="saas-card">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem;">
                <div>
                    <strong style="font-size:1.05rem;">#{selected['id']} · {html.escape(selected['student_name'])}</strong>
                    <span style="color:#64748B;font-size:0.86rem;"> · {html.escape(selected['subject'])}</span>
                </div>
                <div>{render_status_badge(selected['status'])}</div>
            </div>
            <div class="detail-grid">
                <div><strong>Phone:</strong><br>{html.escape(selected['phone'])}</div>
                <div><strong>Email:</strong><br>{html.escape(selected.get('email') or '—')}</div>
                <div><strong>Batch:</strong><br>{html.escape(selected.get('batch_name') or '')}</div>
                <div><strong>Enrolled On:</strong><br>{html.escape(selected['enrollment_date'])}</div>
                <div><strong>Total Fee:</strong><br>₹{selected['fee']:,.2f}</div>
                <div><strong>Amount Paid:</strong><br>₹{paid_total:,.2f}</div>
                <div><strong>Remaining Balance:</strong><br>₹{balance_due:,.2f}</div>
                <div><strong>Remarks:</strong><br>{html.escape(selected.get('remarks') or '—')}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_status, col_edit = st.columns([1, 2], gap="large")

    with col_status:
        with st.form("quick_status_form"):
            st.subheader("Quick Status Update")
            new_status = st.selectbox(
                "Status",
                STATUS_OPTIONS,
                index=STATUS_OPTIONS.index(selected["status"]),
            )
            status_submit = st.form_submit_button("Update Status", type="primary")
            if status_submit:
                try:
                    with st.spinner("Updating status..."):
                        client.update_enrollment_status(selected["id"], new_status)
                    st.session_state["flash_toast"] = (
                        f"Updated {selected['student_name']} to {new_status}."
                    )
                    st.rerun()
                except APIClientError as exc:
                    st.error(f"Could not update status: {exc}")

        @st.dialog("Confirm Enrollment Deletion")
        def _confirm_delete_enrollment_dialog() -> None:
            st.warning(
                f"Are you sure you want to permanently delete **{selected['student_name']}** "
                f"(Enrollment #{selected['id']}) and all associated fee payment records?"
            )
            c_yes, c_no = st.columns(2)
            with c_yes:
                if st.button("Yes, Delete", type="primary", width="stretch"):
                    try:
                        with st.spinner("Deleting enrollment..."):
                            client.delete_enrollment(selected["id"])
                        st.session_state["flash_toast"] = (
                            f"Deleted enrollment #{selected['id']} ({selected['student_name']})."
                        )
                        st.rerun()
                    except APIClientError as exc:
                        st.error(f"Delete failed: {exc}")
            with c_no:
                if st.button("Cancel", width="stretch"):
                    st.rerun()

        st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)
        if st.button("🗑️ Delete Enrollment", width="stretch"):
            _confirm_delete_enrollment_dialog()

    with col_edit:
        with st.form("edit_enrollment_form"):
            st.subheader("Edit Enrollment Details")
            e1, e2 = st.columns(2)
            with e1:
                student_name = st.text_input("Student Name", value=selected["student_name"])
                phone = st.text_input("Phone", value=selected["phone"])
                email = st.text_input("Email", value=selected.get("email") or "")
                subject = st.text_input("Subject", value=selected["subject"])
            with e2:
                batch_ids = [b["id"] for b in batches]
                current_batch_idx = (
                    batch_ids.index(selected["batch_id"])
                    if selected["batch_id"] in batch_ids
                    else 0
                )
                chosen_batch_id = st.selectbox(
                    "Batch",
                    batch_ids,
                    index=current_batch_idx,
                    format_func=lambda bid: (
                        f"{batch_map[bid]['batch_name']} "
                        f"({batch_map[bid]['available_seats']}/{batch_map[bid]['seat_limit']} free)"
                    ),
                )
                fee = st.number_input(
                    "Fee (₹)", min_value=0.0, value=float(selected["fee"]), step=100.0
                )
                enr_date = st.date_input(
                    "Enrollment Date",
                    value=date.fromisoformat(selected["enrollment_date"]),
                )
                edit_status = st.selectbox(
                    "Enrollment Status",
                    STATUS_OPTIONS,
                    index=STATUS_OPTIONS.index(selected["status"]),
                )
            remarks = st.text_area("Remarks", value=selected.get("remarks") or "")
            save_btn = st.form_submit_button("Save Changes", type="primary")
            if save_btn:
                payload = {
                    "student_name": student_name,
                    "phone": phone,
                    "email": email or None,
                    "subject": subject,
                    "batch_id": chosen_batch_id,
                    "fee": fee,
                    "enrollment_date": enr_date.isoformat(),
                    "status": edit_status,
                    "remarks": remarks or None,
                }
                try:
                    with st.spinner("Saving changes..."):
                        client.update_enrollment(selected["id"], payload)
                    st.session_state["flash_toast"] = (
                        f"Saved changes for {student_name}."
                    )
                    st.rerun()
                except APIClientError as exc:
                    st.error(f"Update failed: {exc}")
