"""EDUVANCE Batch Management: visual batch cards, occupancy bars, and CRUD."""

from __future__ import annotations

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
    render_status_badge,
)


def render(client: TuitionAPIClient) -> None:
    render_page_header(
        "Batch Management",
        "Monitor live batch capacity, occupancy percentages, and manage class schedules.",
        badge="Academics",
    )

    try:
        with st.spinner("Loading batches from FastAPI..."):
            batches = client.list_batches()
    except APIClientError as exc:
        st.error(f"Could not load batches: {exc}")
        return

    if not batches:
        render_empty_state(
            "No batches configured",
            "Create your first tuition batch below to begin enrolling students.",
            "layers",
        )
    else:
        st.markdown('<div class="section-title">Active Batches & Capacity</div>', unsafe_allow_html=True)
        cols = st.columns(3, gap="medium")
        for idx, b in enumerate(batches):
            avail = b["available_seats"]
            occ = b["occupancy_percent"]
            if avail == 0:
                status_badge = render_status_badge("Dropped").replace("Dropped", "Full")
                top_color = DANGER
            elif occ >= 80:
                status_badge = render_status_badge("Partial").replace("Partial", "Near Full")
                top_color = WARNING
            else:
                status_badge = render_status_badge("Completed").replace("Completed", "Open")
                top_color = SUCCESS

            with cols[idx % 3]:
                st.markdown(
                    f'<div class="saas-card" style="border-top:3px solid {top_color};">'
                    f'<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:0.5rem;">'
                    f'<div>'
                    f'<div style="font-weight:700;font-size:1.02rem;color:{PRIMARY_NAVY};">{html.escape(b["batch_name"])}</div>'
                    f'<div style="font-size:0.82rem;color:{TEXT_MUTED};margin-top:0.12rem;">'
                    f'{html.escape(b["subject"])} · {html.escape(b["start_time"])}</div>'
                    f"</div>"
                    f"<div>{status_badge}</div>"
                    f"</div>"
                    f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:0.5rem;margin-top:0.85rem;text-align:center;">'
                    f'<div><div style="font-size:0.70rem;color:{TEXT_MUTED};text-transform:uppercase;">Capacity</div>'
                    f'<div style="font-weight:700;color:{PRIMARY_NAVY};">{b["seat_limit"]}</div></div>'
                    f'<div><div style="font-size:0.70rem;color:{TEXT_MUTED};text-transform:uppercase;">Enrolled</div>'
                    f'<div style="font-weight:700;color:{ACCENT_INDIGO};">{b["enrolled_count"]}</div></div>'
                    f'<div><div style="font-size:0.70rem;color:{TEXT_MUTED};text-transform:uppercase;">Available</div>'
                    f'<div style="font-weight:700;color:{top_color};">{avail}</div></div>'
                    f"</div>"
                    f'<div style="font-size:0.78rem;color:{TEXT_MUTED};margin-top:0.7rem;margin-bottom:0.35rem;font-weight:600;">'
                    f"Occupancy: {occ}%</div>"
                    f'<div style="width:100%;height:7px;background:#E2E8F0;border-radius:999px;overflow:hidden;">'
                    f'<div style="width:{min(max(occ, 0.0), 100.0)}%;height:100%;background:linear-gradient(90deg,{PRIMARY_NAVY},{ACCENT_INDIGO});border-radius:999px;"></div>'
                    f"</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

    st.divider()
    col_create, col_manage = st.columns(2, gap="large")

    with col_create:
        st.markdown('<div class="section-title">Create New Batch</div>', unsafe_allow_html=True)
        with st.form("create_batch_form", clear_on_submit=True):
            batch_name = st.text_input("Batch Name *", placeholder="e.g. Biology Morning D")
            subject = st.text_input("Subject *", placeholder="e.g. Biology")
            seat_limit = st.number_input("Maximum Seat Capacity *", min_value=1, value=20, step=1)
            start_time = st.text_input("Start Time *", placeholder="e.g. 09:00 AM")
            if st.form_submit_button("Create Batch", type="primary"):
                if not batch_name.strip() or not subject.strip() or not start_time.strip():
                    st.error("Please fill in Batch Name, Subject, and Start Time.")
                else:
                    try:
                        with st.spinner("Creating batch..."):
                            created = client.create_batch(
                                {
                                    "batch_name": batch_name,
                                    "subject": subject,
                                    "seat_limit": int(seat_limit),
                                    "start_time": start_time,
                                }
                            )
                        st.session_state["flash_toast"] = f"Created batch '{created['batch_name']}'."
                        st.rerun()
                    except APIClientError as exc:
                        st.error(f"Create failed: {exc}")

    with col_manage:
        st.markdown('<div class="section-title">Edit or Delete Batch</div>', unsafe_allow_html=True)
        if not batches:
            render_empty_state("No batch selected", "Create a batch first to edit or delete it.", "layers")
            return

        batch_options = {f"#{b['id']} — {b['batch_name']}": b for b in batches}
        selected_label = st.selectbox("Select Batch", list(batch_options.keys()))
        selected = batch_options[selected_label]

        with st.form("edit_batch_form"):
            upd_name = st.text_input("Batch Name", value=selected["batch_name"])
            upd_subject = st.text_input("Subject", value=selected["subject"])
            upd_limit = st.number_input(
                "Maximum Seat Capacity", min_value=1, value=int(selected["seat_limit"]), step=1
            )
            upd_time = st.text_input("Start Time", value=selected["start_time"])
            if st.form_submit_button("Save Batch Changes", type="primary"):
                try:
                    with st.spinner("Updating batch..."):
                        client.update_batch(
                            selected["id"],
                            {
                                "batch_name": upd_name,
                                "subject": upd_subject,
                                "seat_limit": int(upd_limit),
                                "start_time": upd_time,
                            },
                        )
                    st.session_state["flash_toast"] = f"Updated batch '{upd_name}'."
                    st.rerun()
                except APIClientError as exc:
                    st.error(f"Update failed: {exc}")

        @st.dialog("Confirm Batch Deletion")
        def _confirm_delete_batch_dialog() -> None:
            st.warning(
                f"Delete batch **{selected['batch_name']}** (#{selected['id']})? "
                "Batches with existing enrollments cannot be deleted."
            )
            c_yes, c_no = st.columns(2)
            with c_yes:
                if st.button("Yes, Delete", type="primary", width="stretch"):
                    try:
                        with st.spinner("Deleting batch..."):
                            client.delete_batch(selected["id"])
                        st.session_state["flash_toast"] = f"Deleted batch '{selected['batch_name']}'."
                        st.rerun()
                    except APIClientError as exc:
                        st.error(f"Delete failed: {exc}")
            with c_no:
                if st.button("Cancel", width="stretch"):
                    st.rerun()

        if st.button("🗑️ Delete Batch", width="stretch"):
            _confirm_delete_batch_dialog()
