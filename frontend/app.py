"""EDUVANCE — Intelligent Tuition Management Platform (Streamlit Entry Point)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from frontend.api_client import APIClientError, DEFAULT_API_URL, TuitionAPIClient
from frontend.theme import inject_custom_css, lucide_icon, render_topbar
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
    page_title="EDUVANCE — Intelligent Tuition Management Platform",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()

if "flash_toast" in st.session_state:
    st.toast(st.session_state.pop("flash_toast"), icon="✅")

if "api_base_url" not in st.session_state:
    st.session_state["api_base_url"] = DEFAULT_API_URL

client = TuitionAPIClient(st.session_state["api_base_url"])

SIDEBAR_NAV = [
    ("Dashboard", "📊"),
    ("Students", "👥"),
    ("Add Enrollment", "➕"),
    ("Batches", "🗂️"),
    ("Fee Management", "💳"),
    ("Reports & Analytics", "📈"),
    ("Settings", "⚙️"),
]

nav_names = [name for name, _ in SIDEBAR_NAV]
if "pending_nav_page" in st.session_state:
    pending = st.session_state.pop("pending_nav_page")
    if pending in nav_names:
        st.session_state["nav_page"] = pending

if "nav_page" not in st.session_state or st.session_state["nav_page"] not in nav_names:
    st.session_state["nav_page"] = "Dashboard"

# Check if user drilled into Student Details sub-page
active_view = st.session_state.get("sub_page") or st.session_state["nav_page"]

with st.sidebar:
    logo_svg = lucide_icon("graduation-cap", size=20, color="#FFFFFF")
    st.markdown(
        f'<div class="brand-box">'
        f'<div class="brand-logo">{logo_svg}</div>'
        f"<div>"
        f'<div class="brand-title">EDUVANCE</div>'
        f'<div class="brand-sub">Intelligent Tuition Platform</div>'
        f"</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    def _on_nav_change() -> None:
        st.session_state["sub_page"] = None

    selected_nav = st.radio(
        "Navigation",
        nav_names,
        key="nav_page",
        on_change=_on_nav_change,
        format_func=lambda name: f"{dict(SIDEBAR_NAV)[name]}  {name}",
        label_visibility="collapsed",
    )

    st.divider()
    api_online = False
    warning_count = 0
    try:
        client.health_check()
        api_online = True
        stats_summary = client.get_dashboard_stats()
        warning_count = len(stats_summary.get("capacity_warnings", []))
    except APIClientError:
        api_online = False

    if api_online:
        st.markdown(
            '<span class="status-badge" style="background:rgba(16,185,129,0.16);color:#6EE7B7;border:1px solid rgba(16,185,129,0.4);">'
            '<span class="live-dot"></span>API Connected</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<span class="status-badge" style="background:rgba(239,68,68,0.18);color:#FCA5A5;border:1px solid rgba(239,68,68,0.4);">'
            "● API Offline</span>",
            unsafe_allow_html=True,
        )

    st.caption(f"Endpoint: `{st.session_state['api_base_url']}`")

active_view = st.session_state.get("sub_page") or selected_nav

BREADCRUMB_MAP = {
    "Dashboard": "EDUVANCE / Overview",
    "Students": "EDUVANCE / Directory / Students",
    "Student Details": "EDUVANCE / Directory / Students / Profile",
    "Add Enrollment": "EDUVANCE / Admissions / New Enrollment",
    "Batches": "EDUVANCE / Academics / Batches",
    "Fee Management": "EDUVANCE / Finance / Fee Management",
    "Reports & Analytics": "EDUVANCE / Intelligence / Reports",
    "Settings": "EDUVANCE / System / Settings",
}

render_topbar(
    title=active_view,
    breadcrumb=BREADCRUMB_MAP.get(active_view, "EDUVANCE"),
    warning_count=warning_count,
)

# Topbar quick global search bar
q_col1, q_col2 = st.columns([4.5, 1.2])
with q_col1:
    global_search = st.text_input(
        "Quick Search",
        placeholder="Quick search students by name, phone, email, or subject...",
        label_visibility="collapsed",
        key="topbar_global_search",
    )
with q_col2:
    if st.button("🔎 Find Student", width="stretch"):
        st.session_state["students_prefill_search"] = global_search
        st.session_state["sub_page"] = None
        st.session_state["pending_nav_page"] = "Students"
        st.rerun()

PAGE_ROUTER = {
    "Dashboard": dashboard.render,
    "Students": enrollments.render,
    "Student Details": student_details.render,
    "Add Enrollment": add_enrollment.render,
    "Batches": batches.render,
    "Fee Management": fees.render,
    "Reports & Analytics": reports.render,
    "Settings": settings.render,
}

PAGE_ROUTER[active_view](client)
