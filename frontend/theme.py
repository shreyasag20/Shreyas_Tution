"""Next-gen SaaS design system: midnight-navy sidebar, Bento KPI cards, and micro-animations."""

from __future__ import annotations

import html
import streamlit as st

NAVY_PRIMARY = "#1E3A8A"
NAVY_DARK = "#0F172A"
SKY_ACCENT = "#0EA5E9"
INDIGO_ACCENT = "#6366F1"
BG_PAGE = "#F4F7FB"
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
    """Apply commercial SaaS styling, midnight sidebar, mesh canvas, and animations."""
    st.markdown(
        f"""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

            @keyframes fadeInUp {{
                from {{ opacity: 0; transform: translateY(8px); }}
                to {{ opacity: 1; transform: translateY(0); }}
            }}

            @keyframes pulseGlow {{
                0%, 100% {{ box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.55); }}
                50% {{ box-shadow: 0 0 0 6px rgba(34, 197, 94, 0); }}
            }}

            @keyframes gradientShift {{
                0% {{ background-position: 0% 50%; }}
                50% {{ background-position: 100% 50%; }}
                100% {{ background-position: 0% 50%; }}
            }}

            /* Dimensional Mesh Canvas */
            .stApp {{
                background:
                    radial-gradient(at 10% 0%, rgba(14, 165, 233, 0.10) 0px, transparent 45%),
                    radial-gradient(at 92% 6%, rgba(99, 102, 241, 0.08) 0px, transparent 40%),
                    {BG_PAGE};
                color: {TEXT_PRIMARY};
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            }}

            h1, h2, h3, .section-title, .page-header h1 {{
                font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
                letter-spacing: -0.02em;
            }}

            .block-container {{
                padding-top: 1.5rem;
                padding-bottom: 2.5rem;
                max-width: 1340px;
            }}

            /* Midnight Navy Command Sidebar */
            section[data-testid="stSidebar"] {{
                background: linear-gradient(180deg, #0B1120 0%, #0F172A 55%, #16223F 100%);
                border-right: 1px solid rgba(255, 255, 255, 0.08);
            }}

            section[data-testid="stSidebar"] * {{
                color: #E2E8F0;
            }}

            section[data-testid="stSidebar"] hr {{
                border-color: rgba(255, 255, 255, 0.10);
            }}

            section[data-testid="stSidebar"] div[role="radiogroup"] > label {{
                display: flex;
                align-items: center;
                padding: 0.6rem 0.9rem;
                margin-bottom: 0.28rem;
                border-radius: 11px;
                border: 1px solid transparent;
                transition: all 0.18s cubic-bezier(0.22, 1, 0.36, 1);
                cursor: pointer;
                font-weight: 500;
                color: #CBD5E1 !important;
            }}

            section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {{
                background: rgba(255, 255, 255, 0.07);
                border-color: rgba(255, 255, 255, 0.10);
                color: #FFFFFF !important;
                transform: translateX(3px);
            }}

            section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {{
                background: linear-gradient(90deg, rgba(14, 165, 233, 0.24), rgba(99, 102, 241, 0.18));
                border-color: rgba(56, 189, 248, 0.48);
                color: #FFFFFF !important;
                font-weight: 600;
                box-shadow: 0 4px 14px rgba(14, 165, 233, 0.18);
            }}

            section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {{
                display: none;
            }}

            /* Forms & Inputs */
            div[data-testid="stForm"] {{
                background-color: rgba(255, 255, 255, 0.92);
                backdrop-filter: blur(8px);
                border: 1px solid {BORDER_SUBTLE};
                border-radius: 16px;
                padding: 1.3rem 1.4rem;
                box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
            }}

            /* DataFrames */
            div[data-testid="stDataFrame"] {{
                background-color: {BG_CARD};
                border: 1px solid {BORDER_SUBTLE};
                border-radius: 14px;
                overflow: hidden;
                box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
            }}

            /* Tabs */
            button[data-baseweb="tab"] {{
                font-weight: 600;
                font-size: 0.9rem;
                padding: 0.65rem 1.05rem;
            }}

            /* Progress bars */
            div[data-testid="stProgress"] > div > div > div > div {{
                background: linear-gradient(90deg, {NAVY_PRIMARY}, {SKY_ACCENT}, {INDIGO_ACCENT});
                border-radius: 999px;
            }}

            /* Primary buttons */
            .stButton > button[kind="primary"],
            .stFormSubmitButton > button[kind="primary"] {{
                background: linear-gradient(135deg, {NAVY_PRIMARY} 0%, #2563EB 100%);
                border: none;
                color: #FFFFFF;
                border-radius: 11px;
                font-weight: 600;
                padding: 0.52rem 1.2rem;
                box-shadow: 0 4px 12px rgba(37, 99, 235, 0.28);
                transition: all 0.18s cubic-bezier(0.22, 1, 0.36, 1);
            }}

            .stButton > button[kind="primary"]:hover,
            .stFormSubmitButton > button[kind="primary"]:hover {{
                transform: translateY(-2px);
                box-shadow: 0 8px 20px rgba(37, 99, 235, 0.36);
            }}

            /* Secondary & Download buttons */
            .stButton > button[kind="secondary"],
            .stDownloadButton > button {{
                border-radius: 11px;
                border: 1px solid {BORDER_SUBTLE};
                background-color: {BG_CARD};
                color: {NAVY_DARK};
                font-weight: 600;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
                transition: all 0.16s ease;
            }}

            .stButton > button[kind="secondary"]:hover,
            .stDownloadButton > button:hover {{
                border-color: {SKY_ACCENT};
                background-color: #F0F9FF;
                transform: translateY(-1px);
            }}

            /* Bento SaaS Cards */
            .saas-card {{
                background: rgba(255, 255, 255, 0.94);
                backdrop-filter: blur(8px);
                border: 1px solid {BORDER_SUBTLE};
                border-radius: 16px;
                padding: 1.2rem 1.3rem;
                box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04), 0 8px 24px rgba(15, 23, 42, 0.03);
                margin-bottom: 0.9rem;
                transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.2s ease, border-color 0.2s ease;
                animation: fadeInUp 0.28s ease-out;
            }}

            .saas-card:hover {{
                transform: translateY(-3px);
                border-color: rgba(14, 165, 233, 0.40);
                box-shadow: 0 12px 28px rgba(15, 23, 42, 0.08);
            }}

            .kpi-header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 0.5rem;
            }}

            .kpi-label {{
                font-size: 0.75rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                color: {TEXT_MUTED};
            }}

            .kpi-icon {{
                width: 34px;
                height: 34px;
                border-radius: 10px;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                font-size: 1rem;
                background: linear-gradient(135deg, #EFF6FF, #E0F2FE);
                border: 1px solid rgba(14, 165, 233, 0.22);
            }}

            .kpi-value {{
                font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
                font-variant-numeric: tabular-nums;
                font-size: 1.9rem;
                font-weight: 800;
                color: {NAVY_DARK};
                line-height: 1.15;
            }}

            .kpi-sub {{
                font-size: 0.81rem;
                color: {SKY_ACCENT};
                font-weight: 600;
                margin-top: 0.38rem;
            }}

            /* Animated Gradient Hero Header */
            .page-header {{
                background: linear-gradient(125deg, #0F172A 0%, {NAVY_PRIMARY} 48%, {SKY_ACCENT} 100%);
                background-size: 180% 180%;
                animation: gradientShift 12s ease infinite, fadeInUp 0.24s ease-out;
                color: #FFFFFF;
                border-radius: 18px;
                padding: 1.45rem 1.75rem;
                margin-bottom: 1.2rem;
                box-shadow: 0 10px 28px rgba(15, 23, 42, 0.16);
                border: 1px solid rgba(255, 255, 255, 0.12);
            }}

            .page-header-pill {{
                display: inline-block;
                font-size: 0.68rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                padding: 0.2rem 0.6rem;
                border-radius: 999px;
                background: rgba(255, 255, 255, 0.14);
                border: 1px solid rgba(255, 255, 255, 0.22);
                margin-bottom: 0.5rem;
                color: #E0F2FE;
            }}

            .page-header h1 {{
                margin: 0;
                font-size: 1.65rem;
                font-weight: 800;
                color: #FFFFFF;
            }}

            .page-header p {{
                margin: 0.35rem 0 0 0;
                font-size: 0.93rem;
                color: rgba(255, 255, 255, 0.88);
            }}

            .section-title {{
                font-size: 1.06rem;
                font-weight: 700;
                color: {NAVY_DARK};
                margin: 0.75rem 0 0.75rem 0;
            }}

            .status-badge {{
                display: inline-block;
                padding: 0.22rem 0.68rem;
                border-radius: 9999px;
                font-size: 0.75rem;
                font-weight: 600;
                line-height: 1.4;
            }}

            .live-dot {{
                display: inline-block;
                width: 8px;
                height: 8px;
                border-radius: 50%;
                background-color: #22C55E;
                margin-right: 6px;
                animation: pulseGlow 2s infinite;
            }}

            .brand-box {{
                background: linear-gradient(135deg, rgba(14, 165, 233, 0.22), rgba(99, 102, 241, 0.22));
                border: 1px solid rgba(255, 255, 255, 0.16);
                color: #FFFFFF;
                border-radius: 14px;
                padding: 1rem 1.05rem;
                margin-bottom: 1.05rem;
                backdrop-filter: blur(8px);
            }}

            .brand-box .brand-title {{
                font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
                font-size: 1.06rem;
                font-weight: 800;
                margin: 0;
                color: #FFFFFF;
            }}

            .brand-box .brand-sub {{
                font-size: 0.75rem;
                color: #BAE6FD;
                margin: 0.2rem 0 0 0;
            }}

            .detail-grid {{
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                gap: 0.75rem;
                font-size: 0.87rem;
                color: #334155;
            }}

            @media (max-width: 768px) {{
                .block-container {{
                    padding-top: 1rem;
                    padding-left: 0.9rem;
                    padding-right: 0.9rem;
                }}
                .page-header {{
                    padding: 1.05rem 1.2rem;
                }}
                .page-header h1 {{
                    font-size: 1.3rem;
                }}
                .kpi-value {{
                    font-size: 1.5rem;
                }}
                .detail-grid {{
                    grid-template-columns: repeat(2, 1fr);
                }}
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, badge: str = "Tuition Command Center") -> None:
    """Render an animated gradient SaaS header banner."""
    st.markdown(
        f'<div class="page-header">'
        f'<div class="page-header-pill">{html.escape(badge)}</div>'
        f"<h1>{html.escape(title)}</h1>"
        f"<p>{html.escape(subtitle)}</p>"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtext: str = "",
    icon: str = "",
    accent_color: str = SKY_ACCENT,
) -> None:
    """Render a Bento KPI card with zero-indented HTML, icon halo, and accent bar."""
    sub_html = f'<div class="kpi-sub">{html.escape(subtext)}</div>' if subtext else ""
    icon_html = f'<span class="kpi-icon">{html.escape(icon)}</span>' if icon else ""
    st.markdown(
        f'<div class="saas-card" style="border-top: 3px solid {accent_color};">'
        f'<div class="kpi-header">'
        f'<div class="kpi-label">{html.escape(label)}</div>'
        f"{icon_html}"
        f"</div>"
        f'<div class="kpi-value">{html.escape(value)}</div>'
        f"{sub_html}"
        f"</div>",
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
