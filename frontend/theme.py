"""EDUVANCE SaaS Design System: Linear/Stripe-inspired tokens, Lucide SVG icons, and components."""

from __future__ import annotations

import html
import streamlit as st

# Official EDUVANCE Colour System
PRIMARY_NAVY = "#172554"
ACCENT_INDIGO = "#6366F1"
BG_CANVAS = "#F8FAFC"
SURFACE = "#FFFFFF"
BORDER = "#E2E8F0"
SUCCESS = "#10B981"
WARNING = "#F59E0B"
DANGER = "#EF4444"
TEXT_PRIMARY = "#0F172A"
TEXT_MUTED = "#64748B"

# Backward-compatible aliases for chart modules
NAVY_PRIMARY = PRIMARY_NAVY
SKY_ACCENT = ACCENT_INDIGO

STATUS_STYLES: dict[str, tuple[str, str, str]] = {
    "Enrolled": ("#ECFDF5", "#065F46", "#A7F3D0"),
    "Completed": ("#EEF2FF", "#3730A3", "#C7D2FE"),
    "Dropped": ("#FEF2F2", "#991B1B", "#FECACA"),
    "Paid": ("#ECFDF5", "#065F46", "#A7F3D0"),
    "Partial": ("#FFFBEB", "#92400E", "#FDE68A"),
    "Pending": ("#EFF6FF", "#1E40AF", "#BFDBFE"),
    "Refunded": ("#FEF2F2", "#991B1B", "#FECACA"),
}

_LUCIDE_PATHS: dict[str, str] = {
    "layout-dashboard": '<rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "user-plus": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="19" x2="19" y1="8" y2="14"/><line x1="22" x2="16" y1="11" y2="11"/>',
    "layers": '<path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
    "credit-card": '<rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" x2="22" y1="10" y2="10"/>',
    "bar-chart-3": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "settings": '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
    "graduation-cap": '<path d="M21.42 10.922a1 1 0 0 0-.019-1.838L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.832l8.57 3.908a2 2 0 0 0 1.66 0z"/><path d="M22 10v6"/><path d="M6 12.5V16a6 3 0 0 0 12 0v-3.5"/>',
    "check-circle-2": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "user-x": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="17" x2="22" y1="8" y2="13"/><line x1="22" x2="17" y1="8" y2="13"/>',
    "wallet": '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
    "armchair": '<path d="M19 9V6a2 2 0 0 0-2-2H7a2 2 0 0 0-2 2v3"/><path d="M3 16a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-5a2 2 0 0 0-4 0v2H7v-2a2 2 0 0 0-4 0Z"/><path d="M5 18v2"/><path d="M19 18v2"/>',
    "bell": '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
    "calendar": '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
    "alert-triangle": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "inbox": '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
}


def lucide_icon(name: str, size: int = 18, color: str = "currentColor") -> str:
    """Return a crisp inline Lucide SVG icon."""
    paths = _LUCIDE_PATHS.get(name, _LUCIDE_PATHS["layers"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle;flex-shrink:0;">'
        f"{paths}</svg>"
    )


def inject_custom_css() -> None:
    """Apply EDUVANCE enterprise SaaS CSS tokens, typography, and micro-interactions."""
    st.markdown(
        f"""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

            @keyframes fadeInUp {{
                from {{ opacity: 0; transform: translateY(6px); }}
                to {{ opacity: 1; transform: translateY(0); }}
            }}

            @keyframes pulseDot {{
                0%, 100% {{ box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.55); }}
                50% {{ box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }}
            }}

            @keyframes shimmer {{
                0% {{ background-position: -400px 0; }}
                100% {{ background-position: 400px 0; }}
            }}

            .stApp {{
                background-color: {BG_CANVAS};
                color: {TEXT_PRIMARY};
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            }}

            h1, h2, h3, .section-title {{
                font-family: 'Inter', sans-serif;
                letter-spacing: -0.02em;
            }}

            /* Hide Deploy button and menu while keeping header & sidebar toggle visible */
            .stAppDeployButton,
            #MainMenu {{
                visibility: hidden !important;
                display: none !important;
            }}

            header[data-testid="stHeader"] {{
                background: transparent !important;
            }}

            [data-testid="collapsedControl"],
            [data-testid="stSidebarCollapsedControl"],
            button[data-testid="stExpandSidebarButton"],
            button[data-testid="stSidebarCollapseButton"] {{
                visibility: visible !important;
                display: inline-flex !important;
                opacity: 1 !important;
            }}

            .block-container,
            div[data-testid="stMainBlockContainer"] {{
                padding-top: 2.6rem !important;
                padding-bottom: 2.5rem !important;
                padding-left: 2rem !important;
                padding-right: 2rem !important;
                max-width: 100% !important;
                width: 100% !important;
            }}

            /* Sidebar */
            section[data-testid="stSidebar"] {{
                background-color: {PRIMARY_NAVY};
                border-right: 1px solid rgba(255, 255, 255, 0.08);
            }}

            section[data-testid="stSidebar"] * {{
                color: #E2E8F0;
            }}

            section[data-testid="stSidebar"] code {{
                background-color: rgba(255, 255, 255, 0.12) !important;
                color: #BAE6FD !important;
                border: 1px solid rgba(255, 255, 255, 0.18);
                border-radius: 6px;
                padding: 0.1rem 0.4rem;
            }}

            section[data-testid="stSidebar"] hr {{
                border-color: rgba(255, 255, 255, 0.12);
                margin: 0.45rem 0 !important;
            }}

            /* Sidebar Pill Navigation Buttons (compact, zero radio dots, crisp left-alignment) */
            section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] {{
                gap: 0.2rem !important;
            }}

            section[data-testid="stSidebar"] .stButton > button,
            section[data-testid="stSidebar"] button[data-testid^="stBaseButton"] {{
                width: 100% !important;
                display: flex !important;
                justify-content: flex-start !important;
                align-items: center !important;
                text-align: left !important;
                padding: 0.44rem 0.85rem !important;
                border-radius: 10px !important;
                font-size: 0.89rem !important;
                box-shadow: none !important;
                transition: background-color 0.16s ease, color 0.16s ease, border-color 0.16s ease !important;
            }}

            section[data-testid="stSidebar"] button[data-testid^="stBaseButton"] > div,
            section[data-testid="stSidebar"] button[data-testid^="stBaseButton"] div[data-testid="stMarkdownContainer"],
            section[data-testid="stSidebar"] button[data-testid^="stBaseButton"] p {{
                width: 100% !important;
                display: flex !important;
                justify-content: flex-start !important;
                text-align: left !important;
                margin: 0 !important;
            }}

            section[data-testid="stSidebar"] .stButton > button[kind="secondary"],
            section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] {{
                background-color: transparent !important;
                border: 1px solid transparent !important;
                border-left: 3px solid transparent !important;
                color: #CBD5E1 !important;
                font-weight: 500 !important;
            }}

            section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover,
            section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover {{
                background-color: rgba(255, 255, 255, 0.08) !important;
                color: #FFFFFF !important;
                transform: none !important;
            }}

            section[data-testid="stSidebar"] .stButton > button[kind="primary"],
            section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {{
                background: linear-gradient(90deg, rgba(99, 102, 241, 0.34), rgba(99, 102, 241, 0.14)) !important;
                border: 1px solid rgba(129, 140, 248, 0.35) !important;
                border-left: 3px solid #818CF8 !important;
                color: #FFFFFF !important;
                font-weight: 600 !important;
                box-shadow: 0 2px 10px rgba(0, 0, 0, 0.14) !important;
            }}

            section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover,
            section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"]:hover {{
                background-color: rgba(99, 102, 241, 0.36) !important;
                transform: none !important;
            }}

            /* Surfaces: Forms & Tables */
            div[data-testid="stForm"] {{
                background-color: {SURFACE};
                border: 1px solid rgba(15, 23, 42, 0.08);
                border-radius: 16px;
                padding: 20px;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
            }}

            div[data-testid="stDataFrame"] {{
                background-color: {SURFACE};
                border: 1px solid rgba(15, 23, 42, 0.08);
                border-radius: 16px;
                overflow: hidden;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
            }}

            button[data-baseweb="tab"] {{
                font-weight: 600;
                font-size: 0.88rem;
                padding: 0.6rem 1rem;
            }}

            div[data-testid="stProgress"] > div > div > div > div {{
                background: linear-gradient(90deg, {PRIMARY_NAVY}, {ACCENT_INDIGO});
                border-radius: 999px;
                transition: width 0.55s cubic-bezier(0.22, 1, 0.36, 1);
            }}

            /* Keyboard accessibility focus rings */
            button:focus-visible,
            input:focus-visible,
            select:focus-visible,
            textarea:focus-visible,
            section[data-testid="stSidebar"] div[role="radiogroup"] > label:focus-within {{
                outline: 2px solid {ACCENT_INDIGO} !important;
                outline-offset: 2px !important;
            }}

            @media (prefers-reduced-motion: reduce) {{
                *, *::before, *::after {{
                    animation-duration: 0.01ms !important;
                    transition-duration: 0.01ms !important;
                }}
            }}

            /* Buttons */
            .stButton > button,
            .stFormSubmitButton > button,
            .stDownloadButton > button {{
                white-space: nowrap !important;
            }}

            .stButton > button[kind="primary"],
            .stFormSubmitButton > button[kind="primary"],
            button[data-testid="stBaseButton-primary"],
            button[data-testid="stBaseButton-primaryFormSubmit"] {{
                background-color: {ACCENT_INDIGO} !important;
                border: 1px solid {ACCENT_INDIGO} !important;
                color: #FFFFFF !important;
                border-radius: 12px;
                font-weight: 700 !important;
                padding: 0.5rem 1.15rem;
                box-shadow: 0 2px 8px rgba(99, 102, 241, 0.30);
                transition: all 0.16s ease;
            }}

            .stButton > button[kind="primary"] *,
            .stFormSubmitButton > button[kind="primary"] *,
            button[data-testid="stBaseButton-primary"] *,
            button[data-testid="stBaseButton-primaryFormSubmit"] *,
            button[data-testid="stBaseButton-primary"] p,
            button[data-testid="stBaseButton-primary"] span {{
                color: #FFFFFF !important;
                font-weight: 700 !important;
            }}

            .stButton > button[kind="primary"]:hover,
            .stFormSubmitButton > button[kind="primary"]:hover,
            button[data-testid="stBaseButton-primary"]:hover,
            button[data-testid="stBaseButton-primaryFormSubmit"]:hover {{
                background-color: #4F46E5 !important;
                border-color: #4F46E5 !important;
                transform: translateY(-1px);
                box-shadow: 0 4px 12px rgba(99, 102, 241, 0.30);
            }}

            .stButton > button[kind="secondary"],
            .stDownloadButton > button {{
                border-radius: 12px;
                border: 1px solid {BORDER};
                background-color: {SURFACE};
                color: {TEXT_PRIMARY};
                font-weight: 600;
                transition: all 0.16s ease;
            }}

            .stButton > button[kind="secondary"]:hover,
            .stDownloadButton > button:hover {{
                border-color: {ACCENT_INDIGO};
                background-color: #EEF2FF;
                color: {PRIMARY_NAVY};
            }}

            /* Seamless Search Bar & Inputs with Indigo Focus Ring */
            div[data-testid="stTextInput"] div[data-baseweb="input"] {{
                background-color: {SURFACE} !important;
                border: 1px solid rgba(15, 23, 42, 0.10) !important;
                border-radius: 12px !important;
                min-height: 42px;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
                transition: border-color 0.16s ease, box-shadow 0.16s ease;
            }}

            div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within {{
                border-color: {ACCENT_INDIGO} !important;
                box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.16) !important;
            }}

            /* EDUVANCE Top Bar */
            .eduvance-topbar {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                background-color: {SURFACE};
                border: 1px solid rgba(15, 23, 42, 0.08);
                border-radius: 16px;
                padding: 14px 20px;
                margin-bottom: 12px;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
                animation: fadeInUp 0.2s ease-out;
            }}

            .topbar-left {{
                display: flex;
                align-items: baseline;
                gap: 0.55rem;
                flex-wrap: wrap;
            }}

            .topbar-crumb {{
                font-size: 0.76rem;
                font-weight: 600;
                color: {TEXT_MUTED};
                text-transform: uppercase;
                letter-spacing: 0.05em;
            }}

            .topbar-title {{
                font-size: 1.18rem;
                font-weight: 700;
                color: {PRIMARY_NAVY};
                margin: 0;
            }}

            .topbar-right {{
                display: flex;
                align-items: center;
                gap: 0.75rem;
            }}

            .notif-pill {{
                display: inline-flex;
                align-items: center;
                gap: 0.4rem;
                padding: 0.38rem 0.72rem;
                border-radius: 999px;
                font-size: 0.78rem;
                font-weight: 600;
                border: 1px solid {BORDER};
                background-color: {BG_CANVAS};
                color: {TEXT_PRIMARY};
                white-space: nowrap;
            }}

            .profile-chip {{
                display: inline-flex;
                align-items: center;
                gap: 0.55rem;
                padding: 0.32rem 0.75rem 0.32rem 0.38rem;
                border-radius: 999px;
                border: 1px solid {BORDER};
                background-color: {SURFACE};
                white-space: nowrap;
            }}

            .profile-avatar {{
                width: 28px;
                height: 28px;
                border-radius: 50%;
                background: linear-gradient(135deg, {PRIMARY_NAVY}, {ACCENT_INDIGO});
                color: #FFFFFF;
                font-size: 0.74rem;
                font-weight: 700;
                display: inline-flex;
                align-items: center;
                justify-content: center;
            }}

            /* Cards & Chart Containers (Linear / Stripe aesthetic) */
            .saas-card {{
                background-color: {SURFACE};
                border: 1px solid rgba(15, 23, 42, 0.08);
                border-radius: 16px;
                padding: 20px;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
                margin-bottom: 16px;
                transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
                animation: fadeInUp 0.24s ease-out;
            }}

            .saas-card:hover {{
                transform: translateY(-2px);
                border-color: rgba(99, 102, 241, 0.32);
                box-shadow: 0 6px 16px rgba(15, 23, 42, 0.05);
            }}

            div[data-testid="stPlotlyChart"] {{
                background-color: {SURFACE};
                border: 1px solid rgba(15, 23, 42, 0.08);
                border-radius: 16px;
                padding: 8px 4px;
                overflow: hidden;
                box-sizing: border-box;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
                margin-bottom: 16px;
            }}

            .kpi-grid {{
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 16px;
                margin-top: 12px;
                margin-bottom: 20px;
            }}

            .kpi-grid .saas-card {{
                margin-bottom: 0;
                height: 100%;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
            }}

            @media (max-width: 900px) {{
                .kpi-grid {{
                    grid-template-columns: repeat(2, minmax(0, 1fr));
                }}
            }}

            .kpi-header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 0.4rem;
                margin-bottom: 10px;
            }}

            .kpi-label {{
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: {TEXT_MUTED};
                min-width: 0;
            }}

            .kpi-icon-box {{
                width: 34px;
                height: 34px;
                border-radius: 10px;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                flex-shrink: 0;
            }}

            .kpi-value {{
                font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
                font-variant-numeric: tabular-nums;
                font-size: 30px;
                font-weight: 700;
                color: {PRIMARY_NAVY};
                line-height: 1.15;
                letter-spacing: -0.02em;
                white-space: nowrap;
            }}

            .kpi-sub {{
                font-size: 13px;
                color: {TEXT_MUTED};
                font-weight: 500;
                margin-top: 6px;
            }}

            .section-title {{
                font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
                font-size: 15px;
                font-weight: 700;
                color: {PRIMARY_NAVY};
                margin: 16px 0 10px 0;
            }}

            .status-badge {{
                display: inline-block;
                padding: 0.2rem 0.65rem;
                border-radius: 9999px;
                font-size: 0.74rem;
                font-weight: 600;
                line-height: 1.4;
            }}

            .live-dot {{
                display: inline-block;
                width: 8px;
                height: 8px;
                border-radius: 50%;
                background-color: {SUCCESS};
                margin-right: 6px;
                animation: pulseDot 2s infinite;
            }}

            .brand-box {{
                display: flex;
                align-items: center;
                gap: 0.7rem;
                padding: 0.35rem 0.25rem 0.9rem 0.25rem;
            }}

            .brand-logo {{
                width: 36px;
                height: 36px;
                border-radius: 10px;
                background: linear-gradient(135deg, {ACCENT_INDIGO}, #818CF8);
                display: inline-flex;
                align-items: center;
                justify-content: center;
                box-shadow: 0 4px 12px rgba(99, 102, 241, 0.35);
            }}

            .brand-title {{
                font-size: 1.08rem;
                font-weight: 800;
                letter-spacing: 0.04em;
                color: #FFFFFF;
                margin: 0;
                line-height: 1.1;
            }}

            .brand-sub {{
                font-size: 0.70rem;
                color: #94A3B8;
                margin: 0.15rem 0 0 0;
            }}

            .detail-grid {{
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                gap: 0.75rem;
                font-size: 0.87rem;
                color: #334155;
            }}

            .empty-state {{
                background-color: {SURFACE};
                border: 1px dashed {BORDER};
                border-radius: 14px;
                padding: 2rem 1.5rem;
                text-align: center;
                margin: 0.5rem 0 1rem 0;
            }}

            .skeleton-card {{
                height: 108px;
                border-radius: 14px;
                border: 1px solid {BORDER};
                background: linear-gradient(90deg, #F1F5F9 25%, #E2E8F0 50%, #F1F5F9 75%);
                background-size: 800px 108px;
                animation: shimmer 1.4s infinite linear;
            }}

            @media (max-width: 768px) {{
                .block-container {{
                    padding-top: 0.9rem;
                    padding-left: 0.85rem;
                    padding-right: 0.85rem;
                }}
                .eduvance-topbar {{
                    flex-direction: column;
                    align-items: flex-start;
                    gap: 0.65rem;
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


def render_topbar(
    title: str,
    breadcrumb: str,
    warning_count: int = 0,
) -> None:
    """Render the polished EDUVANCE top navigation header."""
    current_user = st.session_state.get("current_user") or {}
    user_name = current_user.get("name", "Shreyas A G")
    user_initials = current_user.get("initials", "SA")

    bell_svg = lucide_icon(
        "bell", size=15, color=WARNING if warning_count > 0 else TEXT_MUTED
    )
    notif_text = (
        f"{warning_count} Capacity Alert{'s' if warning_count != 1 else ''}"
        if warning_count > 0
        else "All Systems Nominal"
    )
    notif_bg = "#FFFBEB" if warning_count > 0 else BG_CANVAS
    notif_border = "#FDE68A" if warning_count > 0 else BORDER

    st.markdown(
        f'<div class="eduvance-topbar">'
        f'<div class="topbar-left">'
        f'<span class="topbar-crumb">{html.escape(breadcrumb)} —</span>'
        f'<span class="topbar-title">{html.escape(title)}</span>'
        f"</div>"
        f'<div class="topbar-right">'
        f'<span class="notif-pill" style="background-color:{notif_bg};border-color:{notif_border};">'
        f"{bell_svg}<span>{html.escape(notif_text)}</span></span>"
        f'<span class="profile-chip">'
        f'<span class="profile-avatar">{html.escape(user_initials)}</span>'
        f'<span style="font-size:0.80rem;font-weight:600;color:{PRIMARY_NAVY};">{html.escape(user_name)}</span>'
        f"</span>"
        f"</div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, badge: str = "EDUVANCE") -> None:
    """Render a clean section subheader card."""
    st.markdown(
        f'<div class="saas-card" style="padding:0.95rem 1.25rem;border-left:4px solid {ACCENT_INDIGO};">'
        f'<div style="font-size:0.72rem;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:{ACCENT_INDIGO};">'
        f"{html.escape(badge)}</div>"
        f'<div style="font-size:1.12rem;font-weight:700;color:{PRIMARY_NAVY};margin-top:0.15rem;">{html.escape(title)}</div>'
        f'<div style="font-size:0.86rem;color:{TEXT_MUTED};margin-top:0.15rem;">{html.escape(subtitle)}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtext: str = "",
    icon: str = "layers",
    accent_color: str = ACCENT_INDIGO,
    icon_bg: str = "#EEF2FF",
) -> None:
    """Render an enterprise KPI card with Lucide SVG icon and zero-indented HTML."""
    icon_svg = lucide_icon(icon, size=18, color=accent_color) if icon in _LUCIDE_PATHS else html.escape(icon)
    sub_html = f'<div class="kpi-sub">{html.escape(subtext)}</div>' if subtext else ""
    st.markdown(
        f'<div class="saas-card">'
        f'<div class="kpi-header">'
        f'<div class="kpi-label">{html.escape(label)}</div>'
        f'<span class="kpi-icon-box" style="background-color:{icon_bg};">{icon_svg}</span>'
        f"</div>"
        f'<div class="kpi-value">{html.escape(value)}</div>'
        f"{sub_html}"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, subtitle: str, icon: str = "inbox") -> None:
    """Render a clean, helpful empty state card."""
    icon_svg = lucide_icon(icon, size=28, color=ACCENT_INDIGO)
    st.markdown(
        f'<div class="empty-state">'
        f'<div style="margin-bottom:0.5rem;">{icon_svg}</div>'
        f'<div style="font-size:0.98rem;font-weight:700;color:{PRIMARY_NAVY};">{html.escape(title)}</div>'
        f'<div style="font-size:0.84rem;color:{TEXT_MUTED};margin-top:0.25rem;">{html.escape(subtitle)}</div>'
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
