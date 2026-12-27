"""Settings view: FastAPI backend URL configuration and connection health check."""

from __future__ import annotations

import streamlit as st

from frontend.api_client import APIClientError, DEFAULT_API_URL, TuitionAPIClient
from frontend.theme import render_page_header


def render(client: TuitionAPIClient) -> None:
    render_page_header(
        "Settings",
        "Configure the FastAPI backend endpoint and verify API connectivity.",
    )

    current_url = st.session_state.get("api_base_url", DEFAULT_API_URL)

    with st.form("api_settings_form"):
        new_url = st.text_input(
            "FastAPI Backend URL",
            value=current_url,
            help="All Streamlit operations communicate with this FastAPI REST API.",
        )
        col1, col2 = st.columns([1.8, 2.2])
        with col1:
            save_clicked = st.form_submit_button("Save & Test Connection", type="primary")

        if save_clicked:
            cleaned = new_url.strip().rstrip("/")
            if not cleaned.startswith(("http://", "https://")):
                st.error("URL must start with http:// or https://")
            else:
                st.session_state["api_base_url"] = cleaned
                test_client = TuitionAPIClient(cleaned)
                try:
                    with st.spinner("Testing FastAPI connection..."):
                        health = test_client.health_check()
                    st.success(f"Connected to FastAPI backend ({health.get('status', 'ok')}).")
                except APIClientError as exc:
                    st.error(f"Connection test failed: {exc}")

    st.markdown(
        f"""
        <div class="saas-card">
            <div class="section-title" style="margin-top:0;">API Documentation & Architecture</div>
            <p style="margin-bottom:0.4rem;color:#475569;font-size:0.92rem;">
                <strong>Active Endpoint:</strong> <code>{current_url}</code>
            </p>
            <p style="margin-bottom:0.4rem;color:#475569;font-size:0.92rem;">
                <strong>Swagger UI:</strong>
                <a href="{current_url}/docs" target="_blank">{current_url}/docs</a>
            </p>
            <p style="margin-bottom:0;color:#475569;font-size:0.92rem;">
                <strong>Architecture:</strong> Streamlit Frontend → HTTP REST API (FastAPI) → SQLite Database
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
