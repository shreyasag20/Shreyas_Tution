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
    """Apply commercial SaaS styling, typography, animations, and responsive rules."""
    st.markdown(
        f"""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700&display=swap');

            @keyframes fadeInUp {{
                from {{
                    opacity: 0;
                    transform: translateY(6px);
                }}
                to {{
                    opacity: 1;
                    transform: translateY(0);
                }}
            }}

            /* Global canvas & typography */
            .stApp {{
                background-color: {BG_PAGE};
                color: {TEXT_PRIMARY};
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            }}

            h1, h2, h3, .section-title, .page-header h1 {{
                font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
                letter-spacing: -0.015em;
            }}

            .block-container {{
                padding-top: 1.65rem;
                padding-bottom: 2.5rem;
                max-width: 1320px;
            }}

            /* Sidebar & pill navigation */
            section[data-testid="stSidebar"] {{
                background-color: {BG_CARD};
                border-right: 1px solid {BORDER_SUBTLE};
            }}

            section[data-testid="stSidebar"] div[role="radiogroup"] > label {{
                display: flex;
                align-items: center;
                padding: 0.55rem 0.85rem;
                margin-bottom: 0.25rem;
                border-radius: 10px;
                border: 1px solid transparent;
                transition: background-color 0.16s ease, border-color 0.16s ease, transform 0.16s ease;
                cursor: pointer;
                font-weight: 500;
                color: {NAVY_DARK};
            }}

            section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {{
                background-color: #F1F5F9;
                border-color: {BORDER_SUBTLE};
            }}

            section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {{
                background: linear-gradient(90deg, rgba(30, 58, 138, 0.10), rgba(14, 165, 233, 0.08));
                border-color: rgba(14, 165, 233, 0.35);
                color: {NAVY_PRIMARY};
                font-weight: 600;
            }}

            section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {{
                display: none;
            }}

            /* Forms & Inputs */
            div[data-testid="stForm"] {{
                background-color: {BG_CARD};
                border: 1px solid {BORDER_SUBTLE};
                border-radius: 14px;
                padding: 1.25rem 1.35rem;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
            }}

            /* DataFrames */
            div[data-testid="stDataFrame"] {{
                background-color: {BG_CARD};
                border: 1px solid {BORDER_SUBTLE};
                border-radius: 12px;
                overflow: hidden;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
            }}

            /* Tabs */
            button[data-baseweb="tab"] {{
                font-weight: 600;
                font-size: 0.9rem;
                padding: 0.6rem 1rem;
            }}

            /* Progress bars */
            div[data-testid="stProgress"] > div > div > div > div {{
                background: linear-gradient(90deg, {NAVY_PRIMARY}, {SKY_ACCENT});
                border-radius: 999px;
            }}

            /* Primary buttons */
            .stButton > button[kind="primary"],
            .stFormSubmitButton > button[kind="primary"] {{
                background-color: {NAVY_PRIMARY};
                border: 1px solid {NAVY_PRIMARY};
                color: #FFFFFF;
                border-radius: 10px;
                font-weight: 600;
                padding: 0.5rem 1.15rem;
                box-shadow: 0 2px 4px rgba(30, 58, 138, 0.16);
                transition: background-color 0.16s ease, transform 0.14s ease, box-shadow 0.16s ease;
            }}

            .stButton > button[kind="primary"]:hover,
            .stFormSubmitButton > button[kind="primary"]:hover {{
                background-color: #1D4ED8;
                border-color: #1D4ED8;
                transform: translateY(-1px);
                box-shadow: 0 4px 10px rgba(30, 58, 138, 0.22);
            }}

            /* Secondary & Download buttons */
            .stButton > button[kind="secondary"],
            .stDownloadButton > button {{
                border-radius: 10px;
                border: 1px solid {BORDER_SUBTLE};
                background-color: {BG_CARD};
                color: {NAVY_DARK};
                font-weight: 500;
                transition: border-color 0.16s ease, background-color 0.16s ease;
            }}

            .stButton > button[kind="secondary"]:hover,
            .stDownloadButton > button:hover {{
                border-color: {SKY_ACCENT};
                background-color: #F0F9FF;
            }}

            /* Reusable SaaS cards */
            .saas-card {{
                background-color: {BG_CARD};
                border: 1px solid {BORDER_SUBTLE};
                border-radius: 14px;
                padding: 1.15rem 1.25rem;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03);
                margin-bottom: 0.85rem;
                transition: transform 0.18s ease, box-shadow 0.18s ease;
                animation: fadeInUp 0.25s ease-out;
            }}

            .saas-card:hover {{
                transform: translateY(-2px);
                box-shadow: 0 6px 16px rgba(15, 23, 42, 0.07);
            }}

            .kpi-header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 0.45rem;
            }}

            .kpi-label {{
                font-size: 0.76rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: {TEXT_MUTED};
            }}

            .kpi-icon {{
                width: 30px;
                height: 30px;
                border-radius: 8px;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                font-size: 0.95rem;
                background-color: #EFF6FF;
                color: {NAVY_PRIMARY};
            }}

            .kpi-value {{
                font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
                font-size: 1.82rem;
                font-weight: 700;
                color: {NAVY_DARK};
                line-height: 1.15;
            }}

            .kpi-sub {{
                font-size: 0.81rem;
                color: {SKY_ACCENT};
                font-weight: 500;
                margin-top: 0.35rem;
            }}

            .page-header {{
                background: linear-gradient(135deg, {NAVY_PRIMARY} 0%, #1E40AF 62%, {SKY_ACCENT} 100%);
                color: #FFFFFF;
                border-radius: 16px;
                padding: 1.35rem 1.65rem;
                margin-bottom: 1.15rem;
                box-shadow: 0 6px 18px rgba(30, 58, 138, 0.16);
                animation: fadeInUp 0.22s ease-out;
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
                color: rgba(255, 255, 255, 0.90);
            }}

            .section-title {{
                font-size: 1.05rem;
                font-weight: 700;
                color: {NAVY_DARK};
                margin: 0.65rem 0 0.75rem 0;
            }}

            .status-badge {{
                display: inline-block;
                padding: 0.2rem 0.65rem;
                border-radius: 9999px;
                font-size: 0.75rem;
                font-weight: 600;
                line-height: 1.4;
            }}

            .brand-box {{
                background: linear-gradient(135deg, {NAVY_PRIMARY}, {SKY_ACCENT});
                color: #FFFFFF;
                border-radius: 12px;
                padding: 1rem 1.05rem;
                margin-bottom: 1rem;
                box-shadow: 0 4px 12px rgba(30, 58, 138, 0.18);
            }}

            .brand-box .brand-title {{
                font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
                font-size: 1.04rem;
                font-weight: 700;
                margin: 0;
            }}

            .brand-box .brand-sub {{
                font-size: 0.76rem;
                opacity: 0.90;
                margin: 0.2rem 0 0 0;
            }}

            .detail-grid {{
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                gap: 0.75rem;
                font-size: 0.87rem;
                color: #334155;
            }}

            /* Responsive adjustments for mobile/tablet */
            @media (max-width: 768px) {{
                .block-container {{
                    padding-top: 1rem;
                    padding-left: 0.9rem;
                    padding-right: 0.9rem;
                }}
                .page-header {{
                    padding: 1rem 1.15rem;
                }}
                .page-header h1 {{
                    font-size: 1.25rem;
                }}
                .kpi-value {{
                    font-size: 1.45rem;
                }}
                .detail-grid {{
                    grid-template-columns: repeat(2, 1fr);
                }}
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


def render_kpi_card(
    label: str,
    value: str,
    subtext: str = "",
    icon: str = "",
    accent_color: str = SKY_ACCENT,
) -> None:
    """Render a rounded white KPI card with subtle shadow, icon badge, and accent border."""
    sub_html = f'<div class="kpi-sub">{html.escape(subtext)}</div>' if subtext else ""
    icon_html = f'<span class="kpi-icon">{html.escape(icon)}</span>' if icon else ""
    st.markdown(
        f"""
        <div class="saas-card" style="border-top: 3px solid {accent_color};">
            <div class="kpi-header">
                <div class="kpi-label">{html.escape(label)}</div>
                {icon_html}
            </div>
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
