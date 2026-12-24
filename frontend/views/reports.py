"""Reports & Analytics view: batch, subject, status, fee reports, and CSV exports."""

from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import APIClientError, TuitionAPIClient
from frontend.theme import NAVY_PRIMARY, SKY_ACCENT, render_kpi_card, render_page_header


def render(client: TuitionAPIClient) -> None:
    render_page_header(
        "Reports & Analytics",
        "Generate subject, batch, student status, and fee collection reports with date filtering and CSV exports.",
    )

    # Date-based filtering bar
    d1, d2, d3 = st.columns([1.3, 1.2, 1.2])
    with d1:
        use_date_filter = st.checkbox("Filter reports by enrollment date", value=False)
    start_date_str = None
    end_date_str = None
    if use_date_filter:
        with d2:
            start_date_str = st.date_input("From Date", value=date(2026, 1, 1)).isoformat()
        with d3:
            end_date_str = st.date_input("To Date", value=date.today()).isoformat()

    try:
        with st.spinner("Generating reports from FastAPI..."):
            reports = client.get_reports(
                start_date=start_date_str, end_date=end_date_str
            )
            batches = client.list_batches()
    except APIClientError as exc:
        st.error(f"Failed to load reports: {exc}")
        return

    tab_batch, tab_subject, tab_status, tab_fees, tab_export = st.tabs(
        [
            "Batch Occupancy",
            "Subject-wise Report",
            "Student Status Report",
            "Fee Collection Report",
            "CSV Exports",
        ]
    )

    # 1. Batch Occupancy & Batch-wise Enrollment Report
    with tab_batch:
        batch_df = pd.DataFrame(reports.get("batch_utilization", []))
        if batch_df.empty:
            st.info("No batch data available. Create a batch in Batch Management first.")
        else:
            total_cap = int(batch_df["seat_limit"].sum())
            total_occ = int(batch_df["enrolled_count"].sum())
            total_avail = int(batch_df["available_seats"].sum())
            overall_occ_pct = round((total_occ / total_cap) * 100, 2) if total_cap > 0 else 0.0

            b1, b2, b3 = st.columns(3)
            with b1:
                render_kpi_card("Total Seat Capacity", str(total_cap), f"{len(batch_df)} batches")
            with b2:
                render_kpi_card("Active Occupied Seats", str(total_occ), f"{overall_occ_pct}% overall occupancy")
            with b3:
                render_kpi_card("Available Seats", str(total_avail), "Remaining open seats")

            st.dataframe(batch_df, use_container_width=True, hide_index=True)
            st.bar_chart(batch_df.set_index("batch_name")[["enrolled_count", "available_seats"]])
            st.download_button(
                "⬇️ Download Batch Occupancy Report (CSV)",
                data=batch_df.to_csv(index=False).encode("utf-8"),
                file_name="batch_occupancy_report.csv",
                mime="text/csv",
            )

    # 2. Subject-wise Enrollment Report
    with tab_subject:
        subj_df = pd.DataFrame(reports.get("subject_summary", []))
        if subj_df.empty:
            st.info("No subject enrollment records found for the selected date range.")
        else:
            st.dataframe(subj_df, use_container_width=True, hide_index=True)
            fig = px.bar(
                subj_df,
                x="subject",
                y=["total_enrollments", "active_enrollments"],
                barmode="group",
                color_discrete_map={
                    "total_enrollments": NAVY_PRIMARY,
                    "active_enrollments": SKY_ACCENT,
                },
            )
            st.plotly_chart(fig, use_container_width=True)
            st.download_button(
                "⬇️ Download Subject-wise Report (CSV)",
                data=subj_df.to_csv(index=False).encode("utf-8"),
                file_name="subject_enrollment_report.csv",
                mime="text/csv",
            )

    # 3. Student Status Report
    with tab_status:
        status_df = pd.DataFrame(reports.get("status_summary", []))
        if status_df.empty:
            st.info("No student status records found for the selected date range.")
        else:
            st.dataframe(status_df, use_container_width=True, hide_index=True)
            fig = px.pie(
                status_df,
                names="status",
                values="count",
                hole=0.45,
                color="status",
                color_discrete_map={
                    "Enrolled": NAVY_PRIMARY,
                    "Completed": "#16A34A",
                    "Dropped": "#DC2626",
                },
            )
            st.plotly_chart(fig, use_container_width=True)
            st.download_button(
                "⬇️ Download Student Status Report (CSV)",
                data=status_df.to_csv(index=False).encode("utf-8"),
                file_name="student_status_report.csv",
                mime="text/csv",
            )

    # 4. Fee Collection Report
    with tab_fees:
        fee_df = pd.DataFrame(reports.get("fee_summary", []))
        if fee_df.empty:
            st.info("No fee records found for the selected date range.")
        else:
            total_fee_sum = float(fee_df["total_fee"].sum())
            total_paid_sum = float(fee_df["total_paid"].sum())
            total_due_sum = float(fee_df["balance_due"].sum())

            f1, f2, f3 = st.columns(3)
            with f1:
                render_kpi_card("Total Billed Fee", f"₹{total_fee_sum:,.2f}")
            with f2:
                render_kpi_card("Total Collected", f"₹{total_paid_sum:,.2f}")
            with f3:
                render_kpi_card("Total Balance Due", f"₹{total_due_sum:,.2f}")

            st.dataframe(fee_df, use_container_width=True, hide_index=True)
            st.download_button(
                "⬇️ Download Fee Collection Report (CSV)",
                data=fee_df.to_csv(index=False).encode("utf-8"),
                file_name="fee_collection_report.csv",
                mime="text/csv",
            )

    # 5. All & Filtered Student Records CSV Export
    with tab_export:
        st.markdown('<div class="section-title">Export Student Records to CSV</div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        with c1:
            search_exp = st.text_input("Filter by Name", key="exp_search")
        with c2:
            subjects = sorted({b["subject"] for b in batches})
            subj_exp = st.selectbox("Filter by Subject", ["All"] + subjects, key="exp_subj")
        with c3:
            stat_exp = st.selectbox(
                "Filter by Status", ["All", "Enrolled", "Completed", "Dropped"], key="exp_stat"
            )

        b_col1, b_col2 = st.columns(2)
        with b_col1:
            try:
                all_bytes = client.export_enrollments_csv()
                st.download_button(
                    "⬇️ Export All Student Records (CSV)",
                    data=all_bytes,
                    file_name="all_students.csv",
                    mime="text/csv",
                    type="primary",
                    use_container_width=True,
                )
            except APIClientError as exc:
                st.error(f"Could not prepare export: {exc}")

        with b_col2:
            try:
                filt_bytes = client.export_enrollments_csv(
                    search=search_exp or None,
                    subject=None if subj_exp == "All" else subj_exp,
                    status=None if stat_exp == "All" else stat_exp,
                    start_date=start_date_str,
                    end_date=end_date_str,
                )
                st.download_button(
                    "⬇️ Export Filtered Student Records (CSV)",
                    data=filt_bytes,
                    file_name="filtered_students.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
            except APIClientError as exc:
                st.error(f"Could not prepare filtered export: {exc}")
