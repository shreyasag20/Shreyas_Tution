"""Main Streamlit entry point for the Tuition Class Enrollment Manager."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# Ensure project root is on sys.path when invoked via `streamlit run frontend/app.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from frontend.api_client import APIClientError, DEFAULT_API_URL, TuitionAPIClient
from frontend.theme import inject_custom_css
from frontend.views import (
    add_enrollment,
    batches,
    dashboard,
    enrollments,
    fees,
    reports,
    settings,
    student_details,
)

st.set_page_config(
    page_title="Tuition Class Enrollment Manager",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()

if "api_base_url" not in st.session_state:
    st.session_state["api_base_url"] = DEFAULT_API_URL

client = TuitionAPIClient(st.session_state["api_base_url"])

NAV_ITEMS = [
    ("Dashboard", "📊"),
    ("Student Enrollments", "👥"),
    ("Student Details", "🪪"),
    ("Add Enrollment", "➕"),
    ("Batch Management", "🗂️"),
    ("Fee Management", "💳"),
    ("Reports & Analytics", "📈"),
    ("Settings", "⚙️"),
]

nav_names = [name for name, _ in NAV_ITEMS]
if "nav_page" not in st.session_state or st.session_state["nav_page"] not in nav_names:
    st.session_state["nav_page"] = "Dashboard"

with st.sidebar:
    st.markdown(
        """
        <div class="brand-box">
            <div class="brand-title">🎓 Tuition Manager</div>
            <div class="brand-sub">Education Administration Portal</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    selected_page = st.radio(
        "Navigation",
        nav_names,
        key="nav_page",
        format_func=lambda name: f"{dict(NAV_ITEMS)[name]}  {name}",
        label_visibility="collapsed",
    )

    st.divider()
    try:
        client.health_check()
        st.markdown(
            '<span class="status-badge" style="background:rgba(34,197,94,0.16);color:#86EFAC;border:1px solid rgba(34,197,94,0.4);">'
            '<span class="live-dot"></span>FastAPI Online</span>',
            unsafe_allow_html=True,
        )
    except APIClientError:
        st.markdown(
            '<span class="status-badge" style="background:rgba(239,68,68,0.18);color:#FCA5A5;border:1px solid rgba(239,68,68,0.4);">'
            "● FastAPI Offline</span>",
            unsafe_allow_html=True,
        )

    st.caption(f"Endpoint: `{st.session_state['api_base_url']}`")

PAGE_ROUTER = {
    "Dashboard": dashboard.render,
    "Student Enrollments": enrollments.render,
    "Student Details": student_details.render,
    "Add Enrollment": add_enrollment.render,
    "Batch Management": batches.render,
    "Fee Management": fees.render,
    "Reports & Analytics": reports.render,
    "Settings": settings.render,
}

PAGE_ROUTER[selected_page](client)
