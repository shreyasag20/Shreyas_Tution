"""Reusable SaaS design system, CSS styling, and UI components."""

from __future__ import annotations

import html
import streamlit as st

NAVY_PRIMARY = "#1E3A8A"
NAVY_DARK = "#0F172A"
SKY_ACCENT = "#0EA5E9"
BG_PAGE = "#F8FAFC"
BG_CARD = "#FFFFFF"
BORDER_SUBTLE = "#E2E8F0"
TEXT_PRIMARY = "#0F172A"
TEXT_MUTED = "#64748B"

STATUS_STYLES: dict[str, tuple[str, str, str]] = {
    "Enrolled": ("#DBEAFE", "#1E40AF", "#93C5FD"),
    "Completed": ("#DCFCE7", "#166534", "#86EFAC"),
    "Dropped": ("#FEE2E2", "#991B1B", "#FCA5A5"),
    "Paid": ("#DCFCE7", "#166534", "#86EFAC"),
    "Partial": ("#FEF3C7", "#92400E", "#FCD34D"),
    "Pending": ("#E0F2FE", "#075985", "#7DD3FC"),
    "Refunded": ("#F1F5F9", "#475569", "#CBD5E1"),
}


def inject_custom_css() -> None:
    """Apply clean SaaS styling across the Streamlit application."""
    st.markdown(
        f"""
        <style>
            /* Global canvas & typography */
            .stApp {{
                background-color: {BG_PAGE};
                color: {TEXT_PRIMARY};
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            }}

            .block-container {{
                padding-top: 2rem;
                padding-bottom: 2.5rem;
                max-width: 1280px;
            }}

            /* Sidebar */
            section[data-testid="stSidebar"] {{
                background-color: {BG_CARD};
                border-right: 1px solid {BORDER_SUBTLE};
            }}

            section[data-testid="stSidebar"] .stRadio > label {{
                font-weight: 600;
                color: {NAVY_DARK};
            }}

            /* Primary buttons */
            .stButton > button[kind="primary"],
            .stFormSubmitButton > button[kind="primary"] {{
                background-color: {NAVY_PRIMARY};
                border: 1px solid {NAVY_PRIMARY};
                color: #FFFFFF;
                border-radius: 10px;
                font-weight: 600;
                padding: 0.45rem 1.1rem;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
            }}

            .stButton > button[kind="primary"]:hover,
            .stFormSubmitButton > button[kind="primary"]:hover {{
                background-color: #1D4ED8;
                border-color: #1D4ED8;
            }}

            /* Secondary buttons */
            .stButton > button[kind="secondary"] {{
                border-radius: 10px;
                border: 1px solid {BORDER_SUBTLE};
                background-color: {BG_CARD};
                color: {NAVY_DARK};
                font-weight: 500;
            }}

            /* Reusable SaaS cards */
            .saas-card {{
                background-color: {BG_CARD};
                border: 1px solid {BORDER_SUBTLE};
                border-radius: 14px;
                padding: 1.15rem 1.25rem;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03);
                margin-bottom: 0.85rem;
            }}

            .kpi-label {{
                font-size: 0.78rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.04em;
                color: {TEXT_MUTED};
                margin-bottom: 0.35rem;
            }}

            .kpi-value {{
                font-size: 1.75rem;
                font-weight: 700;
                color: {NAVY_DARK};
                line-height: 1.15;
            }}

            .kpi-sub {{
                font-size: 0.82rem;
                color: {SKY_ACCENT};
                font-weight: 500;
                margin-top: 0.35rem;
            }}

            .page-header {{
                background: linear-gradient(135deg, {NAVY_PRIMARY} 0%, #1E40AF 65%, {SKY_ACCENT} 100%);
                color: #FFFFFF;
                border-radius: 16px;
                padding: 1.35rem 1.6rem;
                margin-bottom: 1.35rem;
                box-shadow: 0 4px 14px rgba(30, 58, 138, 0.14);
            }}

            .page-header h1 {{
                margin: 0;
                font-size: 1.55rem;
                font-weight: 700;
                color: #FFFFFF;
            }}

            .page-header p {{
                margin: 0.35rem 0 0 0;
                font-size: 0.92rem;
                color: rgba(255, 255, 255, 0.88);
            }}

            .section-title {{
                font-size: 1.05rem;
                font-weight: 700;
                color: {NAVY_DARK};
                margin: 0.5rem 0 0.75rem 0;
            }}

            .status-badge {{
                display: inline-block;
                padding: 0.18rem 0.62rem;
                border-radius: 9999px;
                font-size: 0.76rem;
                font-weight: 600;
                line-height: 1.4;
            }}

            .brand-box {{
                background: linear-gradient(135deg, {NAVY_PRIMARY}, {SKY_ACCENT});
                color: #FFFFFF;
                border-radius: 12px;
                padding: 0.95rem 1rem;
                margin-bottom: 1rem;
            }}

            .brand-box .brand-title {{
                font-size: 1.02rem;
                font-weight: 700;
                margin: 0;
            }}

            .brand-box .brand-sub {{
                font-size: 0.76rem;
                opacity: 0.88;
                margin: 0.18rem 0 0 0;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str) -> None:
    """Render a consistent navy-to-sky-blue SaaS header banner."""
    st.markdown(
        f"""
        <div class="page-header">
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtext: str = "") -> None:
    """Render a rounded white KPI card with subtle shadow."""
    sub_html = f'<div class="kpi-sub">{html.escape(subtext)}</div>' if subtext else ""
    st.markdown(
        f"""
        <div class="saas-card">
            <div class="kpi-label">{html.escape(label)}</div>
            <div class="kpi-value">{html.escape(value)}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_badge(status: str) -> str:
    """Return an HTML pill badge for enrollment or payment status."""
    bg, fg, border = STATUS_STYLES.get(
        status, ("#F1F5F9", "#334155", "#CBD5E1")
    )
    return (
        f'<span class="status-badge" '
        f'style="background-color:{bg};color:{fg};border:1px solid {border};">'
        f"{html.escape(status)}</span>"
    )
