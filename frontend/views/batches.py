"""Batch Management view: list, create, edit, and delete tuition batches."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from frontend.api_client import APIClientError, TuitionAPIClient
from frontend.theme import render_page_header


def render(client: TuitionAPIClient) -> None:
    render_page_header(
        "Batch Management",
        "Create tuition batches, monitor seat occupancy, adjust capacity limits, or remove empty batches.",
    )

    try:
        with st.spinner("Loading batches..."):
            batches = client.list_batches()
    except APIClientError as exc:
        st.error(f"Could not load batches: {exc}")
        return

    if batches:
        df = pd.DataFrame(batches)
        st.dataframe(
            df.rename(
                columns={
                    "id": "ID",
                    "batch_name": "Batch Name",
                    "subject": "Subject",
                    "start_time": "Start Time",
                    "seat_limit": "Seat Limit",
                    "enrolled_count": "Active Enrolled",
                    "available_seats": "Available Seats",
                    "occupancy_percent": "Occupancy (%)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )
        for b in batches:
            st.caption(
                f"**{b['batch_name']}** ({b['subject']}) — "
                f"{b['enrolled_count']}/{b['seat_limit']} seats occupied "
                f"({b['occupancy_percent']}%, {b['available_seats']} available)"
            )
            st.progress(min(max(b["occupancy_percent"] / 100.0, 0.0), 1.0))
    else:
        st.info("No batches found.")

    st.divider()
    col_create, col_manage = st.columns(2, gap="large")

    with col_create:
        st.markdown('<div class="section-title">Create New Batch</div>', unsafe_allow_html=True)
        with st.form("create_batch_form", clear_on_submit=True):
            batch_name = st.text_input("Batch Name *", placeholder="e.g. Biology Morning D")
            subject = st.text_input("Subject *", placeholder="e.g. Biology")
            seat_limit = st.number_input("Seat Limit *", min_value=1, value=20, step=1)
            start_time = st.text_input("Start Time *", placeholder="e.g. 09:00 AM")
            if st.form_submit_button("Create Batch", type="primary"):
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
                    st.success(f"Batch '{created['batch_name']}' created (ID #{created['id']}).")
                    st.rerun()
                except APIClientError as exc:
                    st.error(f"Create failed: {exc}")

    with col_manage:
        st.markdown('<div class="section-title">Edit or Delete Batch</div>', unsafe_allow_html=True)
        if not batches:
            st.info("Create a batch first to edit or delete it.")
            return

        batch_options = {f"#{b['id']} — {b['batch_name']}": b for b in batches}
        selected_label = st.selectbox("Select Batch", list(batch_options.keys()))
        selected = batch_options[selected_label]

        with st.form("edit_batch_form"):
            upd_name = st.text_input("Batch Name", value=selected["batch_name"])
            upd_subject = st.text_input("Subject", value=selected["subject"])
            upd_limit = st.number_input(
                "Seat Limit", min_value=1, value=int(selected["seat_limit"]), step=1
            )
            upd_time = st.text_input("Start Time", value=selected["start_time"])
            if st.form_submit_button("Update Batch", type="primary"):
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
                    st.success("Batch updated successfully.")
                    st.rerun()
                except APIClientError as exc:
                    st.error(f"Update failed: {exc}")

        with st.expander("Delete Selected Batch"):
            confirm = st.checkbox(f"Confirm deletion of '{selected['batch_name']}'")
            if st.button("Delete Batch", disabled=not confirm):
                try:
                    with st.spinner("Deleting batch..."):
                        client.delete_batch(selected["id"])
                    st.success("Batch deleted.")
                    st.rerun()
                except APIClientError as exc:
                    st.error(f"Delete failed: {exc}")
