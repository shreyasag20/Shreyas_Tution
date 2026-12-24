"""Fee Management view: record, filter, update, and delete fee payments."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from frontend.api_client import APIClientError, TuitionAPIClient
from frontend.theme import render_page_header

PAYMENT_STATUSES = ["Paid", "Partial", "Pending", "Refunded"]


def render(client: TuitionAPIClient) -> None:
    render_page_header(
        "Fee Management",
        "Record student fee payments, track payment statuses, and review outstanding balances.",
    )

    try:
        with st.spinner("Loading fee data..."):
            enrollments = client.list_enrollments()
            payments = client.list_payments()
            reports = client.get_reports()
    except APIClientError as exc:
        st.error(f"Failed to load fee management data: {exc}")
        return

    fee_summary_rows = reports.get("fee_summary", [])
    fee_summary_map = {row["enrollment_id"]: row for row in fee_summary_rows}

    if fee_summary_rows:
        st.markdown('<div class="section-title">Student Fee Balances</div>', unsafe_allow_html=True)
        summary_display = []
        for row in fee_summary_rows:
            if row["status"] == "Dropped":
                overall = "Dropped"
            elif row["balance_due"] <= 0 and row["total_fee"] > 0:
                overall = "Paid"
            elif row["total_paid"] > 0:
                overall = "Partial"
            else:
                overall = "Pending"
            summary_display.append(
                {
                    "Enrollment ID": row["enrollment_id"],
                    "Student": row["student_name"],
                    "Subject": row["subject"],
                    "Batch": row["batch_name"],
                    "Total Fee (₹)": row["total_fee"],
                    "Amount Paid (₹)": row["total_paid"],
                    "Remaining Balance (₹)": row["balance_due"],
                    "Fee Status": overall,
                }
            )
        st.dataframe(pd.DataFrame(summary_display), use_container_width=True, hide_index=True)
        st.divider()

    col_form, col_list = st.columns([1, 1.45], gap="large")

    with col_form:
        st.markdown('<div class="section-title">Record Fee Payment</div>', unsafe_allow_html=True)
        if not enrollments:
            st.info("No enrollments available. Enroll a student first.")
        else:
            enr_options = {
                f"#{e['id']} — {e['student_name']} ({e['subject']})": e["id"]
                for e in enrollments
            }
            selected_enr_label = st.selectbox("Student Enrollment *", list(enr_options.keys()))
            selected_enr_id = enr_options[selected_enr_label]
            enr_fee_info = fee_summary_map.get(selected_enr_id)
            if enr_fee_info:
                st.info(
                    f"Total Fee: **₹{enr_fee_info['total_fee']:,.2f}** · "
                    f"Paid: **₹{enr_fee_info['total_paid']:,.2f}** · "
                    f"Remaining: **₹{enr_fee_info['balance_due']:,.2f}**"
                )
            with st.form("record_payment_form", clear_on_submit=True):
                amount = st.number_input("Amount (₹) *", min_value=1.0, value=1000.0, step=100.0)
                payment_date = st.date_input("Payment Date *", value=date.today())
                payment_status = st.selectbox("Payment Status *", PAYMENT_STATUSES)
                if st.form_submit_button("Record Payment", type="primary"):
                    try:
                        with st.spinner("Recording payment..."):
                            created = client.create_payment(
                                {
                                    "enrollment_id": selected_enr_id,
                                    "amount": float(amount),
                                    "payment_date": payment_date.isoformat(),
                                    "payment_status": payment_status,
                                }
                            )
                        st.success(f"Payment #{created['id']} recorded successfully.")
                        st.rerun()
                    except APIClientError as exc:
                        st.error(f"Failed to record payment: {exc}")

    with col_list:
        st.markdown('<div class="section-title">Payment History</div>', unsafe_allow_html=True)
        fc1, fc2 = st.columns(2)
        with fc1:
            student_names = sorted({p.get("student_name") or "" for p in payments if p.get("student_name")})
            student_filter = st.selectbox("Filter by Student", ["All"] + student_names)
        with fc2:
            status_filter = st.selectbox("Filter by Status", ["All"] + PAYMENT_STATUSES)

        filtered = [
            p
            for p in payments
            if (status_filter == "All" or p["payment_status"] == status_filter)
            and (student_filter == "All" or p.get("student_name") == student_filter)
        ]

        if not filtered:
            st.info("No payment records match the selected filter.")
        else:
            df = pd.DataFrame(filtered)
            st.dataframe(
                df[["id", "enrollment_id", "student_name", "amount", "payment_date", "payment_status"]].rename(
                    columns={
                        "id": "Payment ID",
                        "enrollment_id": "Enrollment ID",
                        "student_name": "Student",
                        "amount": "Amount (₹)",
                        "payment_date": "Date",
                        "payment_status": "Status",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

            pay_options = {
                f"Payment #{p['id']} — {p.get('student_name', '')} (₹{p['amount']:,.2f})": p
                for p in filtered
            }
            sel_pay_label = st.selectbox("Manage Payment", list(pay_options.keys()))
            sel_pay = pay_options[sel_pay_label]

            u1, u2 = st.columns([2, 1])
            with u1:
                with st.form("update_payment_form"):
                    new_amt = st.number_input(
                        "Amount (₹)", min_value=1.0, value=float(sel_pay["amount"]), step=100.0
                    )
                    new_stat = st.selectbox(
                        "Status",
                        PAYMENT_STATUSES,
                        index=PAYMENT_STATUSES.index(sel_pay["payment_status"]),
                    )
                    if st.form_submit_button("Update Payment", type="primary"):
                        try:
                            with st.spinner("Updating payment..."):
                                client.update_payment(
                                    sel_pay["id"],
                                    {"amount": float(new_amt), "payment_status": new_stat},
                                )
                            st.success("Payment updated.")
                            st.rerun()
                        except APIClientError as exc:
                            st.error(f"Update failed: {exc}")
            with u2:
                st.write("")
                confirm_pay_del = st.checkbox(
                    f"Confirm delete #{sel_pay['id']}"
                )
                if st.button("Delete Payment", disabled=not confirm_pay_del):
                    try:
                        with st.spinner("Deleting payment..."):
                            client.delete_payment(sel_pay["id"])
                        st.success("Payment deleted.")
                        st.rerun()
                    except APIClientError as exc:
                        st.error(f"Delete failed: {exc}")
