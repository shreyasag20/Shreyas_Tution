"""EDUVANCE Executive Dashboard: real-time KPIs, Plotly analytics, and activity."""

from __future__ import annotations

from datetime import datetime
import html
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import APIClientError, TuitionAPIClient
from frontend.theme import (
    ACCENT_INDIGO,
    DANGER,
    PRIMARY_NAVY,
    SUCCESS,
    TEXT_MUTED,
    WARNING,
    lucide_icon,
    render_empty_state,
    render_kpi_card,
    render_status_badge,
)


def _style_plotly_fig(fig: go.Figure, height: int = 265, integer_y: bool = True, max_y: int | None = None) -> go.Figure:
    """Apply consistent EDUVANCE Linear/Stripe chart styling."""
    fig.update_layout(
        height=height,
        margin=dict(l=20, r=20, t=34, b=16),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", color="#0F172A", size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        transition={"duration": 350, "easing": "cubic-in-out"},
    )
    fig.update_xaxes(showgrid=False, linecolor="#E2E8F0")
    yaxis_cfg: dict[str, Any] = {"gridcolor": "#F1F5F9", "zerolinecolor": "#E2E8F0"}
    if integer_y:
        yaxis_cfg["tickformat"] = "d"
        if max_y is not None and max_y <= 10:
            yaxis_cfg["dtick"] = 1
    fig.update_yaxes(**yaxis_cfg)
    return fig


def _render_enrollment_trend(stats: dict[str, Any]) -> None:
    st.markdown('<div class="section-title">Enrollment Trend</div>', unsafe_allow_html=True)
    monthly = stats.get("monthly_admissions", [])
    if not monthly:
        render_empty_state("No trend data yet", "Enroll students to see monthly admission trends.", "bar-chart-3")
        return

    df = pd.DataFrame(monthly)
    fig = px.line(
        df,
        x="month",
        y="admissions",
        markers=True,
        line_shape="spline",
        labels={"month": "Month", "admissions": "Enrollments"},
    )
    fig.update_traces(
        line=dict(color=ACCENT_INDIGO, width=3),
        marker=dict(color=PRIMARY_NAVY, size=9, line=dict(color="#FFFFFF", width=2)),
        fill="tozeroy",
        fillcolor="rgba(99, 102, 241, 0.10)",
    )
    max_adm = int(df["admissions"].max()) if not df.empty else 0
    st.plotly_chart(_style_plotly_fig(fig, max_y=max_adm), width="stretch")


def _render_subject_distribution(stats: dict[str, Any]) -> None:
    st.markdown('<div class="section-title">Subject Distribution</div>', unsafe_allow_html=True)
    subjects = stats.get("subject_enrollments", [])
    if not subjects:
        render_empty_state("No subjects recorded", "Subject counts appear once students enroll.", "layers")
        return

    df = pd.DataFrame(subjects)
    fig = px.bar(
        df,
        x="subject",
        y=["enrolled_count", "total_enrollments"],
        barmode="group",
        labels={"subject": "Subject", "value": "Students", "variable": "Metric"},
        color_discrete_map={
            "enrolled_count": ACCENT_INDIGO,
            "total_enrollments": PRIMARY_NAVY,
        },
    )
    fig.for_each_trace(
        lambda t: t.update(
            name="Active" if t.name == "enrolled_count" else "Total"
        )
    )
    max_subj = int(df[["enrolled_count", "total_enrollments"]].max().max()) if not df.empty else 0
    st.plotly_chart(_style_plotly_fig(fig, max_y=max_subj), width="stretch")


def _render_batch_occupancy(stats: dict[str, Any]) -> None:
    st.markdown('<div class="section-title">Batch Occupancy</div>', unsafe_allow_html=True)
    batches = stats.get("batch_utilization", [])
    if not batches:
        render_empty_state("No batches configured", "Create a batch in Batches to track seat capacity.", "layers")
        return

    df = pd.DataFrame(batches)
    avail_colors = [
        "#FDE68A" if row["enrolled_count"] == 0 else "#C7D2FE"
        for _, row in df.iterrows()
    ]
    avail_labels = [
        "0 active (Open)" if row["enrolled_count"] == 0 else f"{row['available_seats']} open"
        for _, row in df.iterrows()
    ]
    fig = go.Figure(
        data=[
            go.Bar(
                name="Occupied Seats",
                x=df["batch_name"],
                y=df["enrolled_count"],
                marker_color=PRIMARY_NAVY,
            ),
            go.Bar(
                name="Available Seats",
                x=df["batch_name"],
                y=df["available_seats"],
                marker_color=avail_colors,
                text=avail_labels,
                textposition="inside",
                textfont=dict(color="#172554", size=11),
            ),
        ]
    )
    fig.update_layout(barmode="stack", xaxis_title="Batch", yaxis_title="Seats")
    max_seats = int(df["seat_limit"].max()) if not df.empty else 0
    st.plotly_chart(_style_plotly_fig(fig, max_y=max_seats), width="stretch")

    zero_batches = [b["batch_name"] for b in batches if b["enrolled_count"] == 0]
    if zero_batches:
        st.caption(
            f"Open / Needs Enrollment (0 active students): {', '.join(zero_batches)}"
        )


def _render_status_donut(stats: dict[str, Any]) -> None:
    st.markdown('<div class="section-title">Status Breakdown</div>', unsafe_allow_html=True)
    data = [
        {"Status": "Enrolled", "Count": stats["enrolled_count"]},
        {"Status": "Completed", "Count": stats["completed_count"]},
        {"Status": "Dropped", "Count": stats["dropped_count"]},
    ]
    if sum(d["Count"] for d in data) == 0:
        render_empty_state("No status data", "Add enrollments to see status distribution.", "users")
        return

    fig = px.pie(
        pd.DataFrame(data),
        names="Status",
        values="Count",
        hole=0.55,
        color="Status",
        color_discrete_map={
            "Enrolled": ACCENT_INDIGO,
            "Completed": SUCCESS,
            "Dropped": DANGER,
        },
    )
    fig.update_traces(textposition="inside", textinfo="percent+value")
    st.plotly_chart(_style_plotly_fig(fig, integer_y=False), width="stretch")


def render(client: TuitionAPIClient) -> None:
    today_str = datetime.now().strftime("%A, %B %d, %Y")
    cal_svg = lucide_icon("calendar", size=14, color=TEXT_MUTED)
    current_user = st.session_state.get("current_user") or {}
    first_name = current_user.get("name", "Shreyas").split()[0]

    # Full-width greeting strip
    st.markdown(
        f'<div class="saas-card" style="padding:0.85rem 1.25rem;margin-bottom:0.65rem;'
        f'display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">'
        f'<div style="font-size:1.12rem;font-weight:700;color:{PRIMARY_NAVY};">Welcome back, {html.escape(first_name)}</div>'
        f'<div style="display:flex;align-items:center;gap:0.4rem;font-size:0.84rem;color:{TEXT_MUTED};">'
        f"{cal_svg}<span>{html.escape(today_str)}</span>"
        f"</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    # Row 1: Dashboard View Switcher | Row 2: Full-width Quick Action Bar (zero truncation)
    active_section = st.segmented_control(
        "Dashboard View",
        ["All", "Analytics", "Fees & Activity"],
        default="All",
        label_visibility="collapsed",
        key="dashboard_menu_section",
    )
    if active_section is None:
        active_section = "All"

    m1, m2, m3, m4, m5 = st.columns(5, gap="small")
    with m1:
        if st.button("+ Enroll", type="primary", width="stretch"):
            st.session_state["sub_page"] = None
            st.session_state["pending_nav_page"] = "Add Enrollment"
            st.rerun()
    with m2:
        if st.button("👥 Students", width="stretch"):
            st.session_state["sub_page"] = None
            st.session_state["pending_nav_page"] = "Students"
            st.rerun()
    with m3:
        if st.button("💳 Fees", width="stretch"):
            st.session_state["sub_page"] = None
            st.session_state["pending_nav_page"] = "Fee Management"
            st.rerun()
    with m4:
        if st.button("🗂️ Batches", width="stretch"):
            st.session_state["sub_page"] = None
            st.session_state["pending_nav_page"] = "Batches"
            st.rerun()
    with m5:
        if st.button("🔄 Refresh", width="stretch"):
            st.rerun()

    try:
        with st.spinner("Loading live dashboard metrics..."):
            stats = client.get_dashboard_stats()
            recent_payments = client.list_payments()[:5]
    except APIClientError as exc:
        st.error(f"Failed to load dashboard data: {exc}")
        return

    # Compact 6-item Responsive KPI Grid (6-across on desktop, auto-wraps cleanly on smaller widths)
    kpi_items = [
        ("Total", str(stats["total_enrollments"]), "Students", "users", PRIMARY_NAVY, "#EFF6FF"),
        ("Active", str(stats["enrolled_count"]), f"{stats['total_batches']} batches", "graduation-cap", ACCENT_INDIGO, "#EEF2FF"),
        ("Completed", str(stats["completed_count"]), "Graduated", "check-circle-2", SUCCESS, "#ECFDF5"),
        ("Dropped", str(stats["dropped_count"]), "Released seats", "user-x", DANGER, "#FEF2F2"),
        ("Collected", f"₹{stats['total_collected_fees']:,.0f}", f"Due: ₹{stats['total_pending_fees']:,.0f}", "wallet", SUCCESS, "#ECFDF5"),
        ("Open Seats", f"{stats['total_available_seats']}/{stats['total_seat_capacity']}", "Capacity left", "armchair", WARNING, "#FFFBEB"),
    ]
    kpi_cards_html = "".join(
        f'<div class="saas-card">'
        f'<div class="kpi-header">'
        f'<div class="kpi-label">{html.escape(lbl)}</div>'
        f'<span class="kpi-icon-box" style="background-color:{ibg};">{lucide_icon(icn, size=18, color=col)}</span>'
        f"</div>"
        f'<div class="kpi-value">{html.escape(val)}</div>'
        f'<div class="kpi-sub">{html.escape(sub)}</div>'
        f"</div>"
        for lbl, val, sub, icn, col, ibg in kpi_items
    )
    st.markdown(f'<div class="kpi-grid">{kpi_cards_html}</div>', unsafe_allow_html=True)

    # Batch Capacity Warnings
    warnings = stats.get("capacity_warnings", [])
    if warnings:
        st.markdown('<div class="section-title">Batch Capacity Warnings</div>', unsafe_allow_html=True)
        for w in warnings:
            if w["severity"] == "Full":
                st.error(
                    f"**{w['batch_name']}** ({w['subject']}) is **FULL** "
                    f"({w['enrolled_count']}/{w['seat_limit']} seats occupied)."
                )
            else:
                st.warning(
                    f"**{w['batch_name']}** ({w['subject']}) is at **{w['utilization_percent']}%** capacity "
                    f"— only **{w['available_seats']}** seat(s) left."
                )

    # 4 Interactive Charts
    if active_section in ("All", "Analytics"):
        c1, c2 = st.columns(2, gap="large")
        with c1:
            _render_enrollment_trend(stats)
        with c2:
            _render_subject_distribution(stats)

        c3, c4 = st.columns(2, gap="large")
        with c3:
            _render_batch_occupancy(stats)
        with c4:
            _render_status_donut(stats)

    # Recent Student Registrations & Fee Collection Summary
    if active_section in ("All", "Fees & Activity"):
        col_reg, col_fee = st.columns([1.35, 1.0], gap="large")

    with col_reg:
        st.markdown('<div class="section-title">Recent Student Registrations</div>', unsafe_allow_html=True)
        recent = stats.get("recent_enrollments", [])
        if not recent:
            render_empty_state("No registrations yet", "New student enrollments will appear here.", "user-plus")
        else:
            for item in recent:
                badge = render_status_badge(item["status"])
                st.markdown(
                    f'<div class="saas-card" style="padding:0.85rem 1.05rem;margin-bottom:0.55rem;">'
                    f'<div style="display:flex;justify-content:space-between;align-items:center;gap:0.75rem;">'
                    f'<div style="min-width:0;">'
                    f"<strong>#{item['id']} · {html.escape(item['student_name'])}</strong>"
                    f'<div style="font-size:0.82rem;color:{TEXT_MUTED};">'
                    f"{html.escape(item['subject'])} · {html.escape(item.get('batch_name') or '')}"
                    f" · {html.escape(item['phone'])}"
                    f"</div>"
                    f"</div>"
                    f'<div style="text-align:right;white-space:nowrap;flex-shrink:0;">'
                    f"{badge}"
                    f'<div style="font-size:0.80rem;color:#475569;margin-top:0.25rem;">'
                    f"₹{item['fee']:,.2f} · {html.escape(item['enrollment_date'])}"
                    f"</div>"
                    f"</div>"
                    f"</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

    with col_fee:
        st.markdown('<div class="section-title">Fee Collection Summary</div>', unsafe_allow_html=True)
        expected = stats["total_expected_fees"]
        collected = stats["total_collected_fees"]
        refunded = stats["total_refunded_fees"]
        net_collected = max(collected - refunded, 0.0)
        collection_pct = round((collected / expected) * 100, 1) if expected > 0 else 0.0
        st.markdown(
            f'<div class="saas-card">'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:0.75rem;margin-bottom:0.45rem;">'
            f'<span style="color:{TEXT_MUTED};min-width:0;">Expected Fees</span><strong style="white-space:nowrap;flex-shrink:0;">₹{expected:,.2f}</strong></div>'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:0.75rem;margin-bottom:0.45rem;">'
            f'<span style="color:{TEXT_MUTED};min-width:0;">Collected (Gross)</span><strong style="color:{SUCCESS};white-space:nowrap;flex-shrink:0;">₹{collected:,.2f}</strong></div>'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:0.75rem;margin-bottom:0.45rem;">'
            f'<span style="color:{TEXT_MUTED};min-width:0;">Outstanding Balance</span><strong style="color:{WARNING};white-space:nowrap;flex-shrink:0;">₹{stats["total_pending_fees"]:,.2f}</strong></div>'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:0.75rem;margin-bottom:0.45rem;">'
            f'<span style="color:{TEXT_MUTED};min-width:0;">Refunded (Dropped)</span><strong style="color:{DANGER};white-space:nowrap;flex-shrink:0;">₹{refunded:,.2f}</strong></div>'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:0.75rem;margin-bottom:0.55rem;padding-top:0.45rem;border-top:1px solid #E2E8F0;">'
            f'<span style="color:{PRIMARY_NAVY};font-weight:600;min-width:0;">Net Collected</span><strong style="white-space:nowrap;flex-shrink:0;">₹{net_collected:,.2f}</strong></div>'
            f'<div style="font-size:0.80rem;color:{ACCENT_INDIGO};font-weight:600;margin-bottom:0.4rem;">Gross Collection Rate: {collection_pct}%</div>'
            f'<div style="width:100%;height:7px;background:#E2E8F0;border-radius:999px;overflow:hidden;">'
            f'<div style="width:{min(max(collection_pct, 0.0), 100.0)}%;height:100%;background:linear-gradient(90deg,{PRIMARY_NAVY},{ACCENT_INDIGO});border-radius:999px;"></div>'
            f"</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        if recent_payments:
            st.markdown('<div class="section-title">Latest Fee Activity</div>', unsafe_allow_html=True)
            for pay in recent_payments[:5]:
                badge = render_status_badge(pay["payment_status"])
                st.markdown(
                    f'<div class="saas-card" style="padding:0.72rem 1rem;margin-bottom:0.45rem;">'
                    f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                    f"<div><strong>{html.escape(pay.get('student_name') or 'Student')}</strong>"
                    f'<div style="font-size:0.76rem;color:{TEXT_MUTED};">{html.escape(pay["payment_date"])}</div></div>'
                    f'<div style="text-align:right;">{badge}'
                    f'<div style="font-size:0.81rem;font-weight:600;margin-top:0.18rem;">₹{pay["amount"]:,.2f}</div></div>'
                    f"</div></div>",
                    unsafe_allow_html=True,
                )
            if st.button("View all in Fee Management →", width="stretch"):
                st.session_state["sub_page"] = None
                st.session_state["pending_nav_page"] = "Fee Management"
                st.rerun()
