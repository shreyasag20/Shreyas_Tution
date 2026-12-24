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


def _style_plotly_fig(fig: go.Figure, height: int = 320) -> go.Figure:
    """Apply consistent EDUVANCE Linear/Stripe chart styling."""
    fig.update_layout(
        height=height,
        margin=dict(l=14, r=14, t=34, b=14),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", color="#0F172A", size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        transition={"duration": 350, "easing": "cubic-in-out"},
    )
    fig.update_xaxes(showgrid=False, linecolor="#E2E8F0")
    fig.update_yaxes(gridcolor="#F1F5F9", zerolinecolor="#E2E8F0")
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
    st.plotly_chart(_style_plotly_fig(fig), width="stretch")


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
    st.plotly_chart(_style_plotly_fig(fig), width="stretch")


def _render_batch_occupancy(stats: dict[str, Any]) -> None:
    st.markdown('<div class="section-title">Batch Occupancy</div>', unsafe_allow_html=True)
    batches = stats.get("batch_utilization", [])
    if not batches:
        render_empty_state("No batches configured", "Create a batch in Batches to track seat capacity.", "layers")
        return

    df = pd.DataFrame(batches)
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
                marker_color="#C7D2FE",
            ),
        ]
    )
    fig.update_layout(barmode="stack", xaxis_title="Batch", yaxis_title="Seats")
    st.plotly_chart(_style_plotly_fig(fig), width="stretch")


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
    st.plotly_chart(_style_plotly_fig(fig), width="stretch")


def render(client: TuitionAPIClient) -> None:
    today_str = datetime.now().strftime("%A, %B %d, %Y")
    cal_svg = lucide_icon("calendar", size=14, color=TEXT_MUTED)

    w_col, a_col = st.columns([3.2, 2.0])
    with w_col:
        st.markdown(
            f'<div class="saas-card" style="padding:1rem 1.25rem;">'
            f'<div style="font-size:1.15rem;font-weight:700;color:{PRIMARY_NAVY};">Welcome back, Shreyas</div>'
            f'<div style="display:flex;align-items:center;gap:0.4rem;font-size:0.84rem;color:{TEXT_MUTED};margin-top:0.2rem;">'
            f"{cal_svg}<span>{html.escape(today_str)} · Live telemetry from FastAPI</span>"
            f"</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
    with a_col:
        b1, b2, b3 = st.columns(3)
        with b1:
            if st.button("➕ Enroll", type="primary", width="stretch"):
                st.session_state["sub_page"] = None
                st.session_state["pending_nav_page"] = "Add Enrollment"
                st.rerun()
        with b2:
            if st.button("👥 Students", width="stretch"):
                st.session_state["sub_page"] = None
                st.session_state["pending_nav_page"] = "Students"
                st.rerun()
        with b3:
            if st.button("🔄 Refresh", width="stretch"):
                st.rerun()

    try:
        with st.spinner("Loading live dashboard metrics..."):
            stats = client.get_dashboard_stats()
            recent_payments = client.list_payments()[:5]
    except APIClientError as exc:
        st.error(f"Failed to load dashboard data: {exc}")
        return

    # 6 KPI Cards
    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card(
            "Total Students",
            str(stats["total_enrollments"]),
            "All recorded enrollments",
            icon="users",
            accent_color=PRIMARY_NAVY,
            icon_bg="#EFF6FF",
        )
    with k2:
        render_kpi_card(
            "Active Enrollments",
            str(stats["enrolled_count"]),
            f"Across {stats['total_batches']} active batches",
            icon="graduation-cap",
            accent_color=ACCENT_INDIGO,
            icon_bg="#EEF2FF",
        )
    with k3:
        render_kpi_card(
            "Completed Students",
            str(stats["completed_count"]),
            "Finished course track",
            icon="check-circle-2",
            accent_color=SUCCESS,
            icon_bg="#ECFDF5",
        )

    k4, k5, k6 = st.columns(3)
    with k4:
        render_kpi_card(
            "Dropped Students",
            str(stats["dropped_count"]),
            "Released batch seats",
            icon="user-x",
            accent_color=DANGER,
            icon_bg="#FEF2F2",
        )
    with k5:
        render_kpi_card(
            "Total Fee Collection",
            f"₹{stats['total_collected_fees']:,.2f}",
            f"Pending: ₹{stats['total_pending_fees']:,.2f}",
            icon="wallet",
            accent_color=SUCCESS,
            icon_bg="#ECFDF5",
        )
    with k6:
        render_kpi_card(
            "Available Seats",
            f"{stats['total_available_seats']} / {stats['total_seat_capacity']}",
            "Open capacity across batches",
            icon="armchair",
            accent_color=WARNING,
            icon_bg="#FFFBEB",
        )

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
        collection_pct = round((collected / expected) * 100, 1) if expected > 0 else 0.0
        st.markdown(
            f'<div class="saas-card">'
            f'<div style="display:flex;justify-content:space-between;margin-bottom:0.45rem;">'
            f'<span style="color:{TEXT_MUTED};">Expected Fees</span><strong>₹{expected:,.2f}</strong></div>'
            f'<div style="display:flex;justify-content:space-between;margin-bottom:0.45rem;">'
            f'<span style="color:{TEXT_MUTED};">Collected</span><strong style="color:{SUCCESS};">₹{collected:,.2f}</strong></div>'
            f'<div style="display:flex;justify-content:space-between;margin-bottom:0.45rem;">'
            f'<span style="color:{TEXT_MUTED};">Outstanding</span><strong style="color:{WARNING};">₹{stats["total_pending_fees"]:,.2f}</strong></div>'
            f'<div style="display:flex;justify-content:space-between;margin-bottom:0.55rem;">'
            f'<span style="color:{TEXT_MUTED};">Refunded</span><strong>₹{stats["total_refunded_fees"]:,.2f}</strong></div>'
            f'<div style="font-size:0.81rem;color:{ACCENT_INDIGO};font-weight:600;">Collection Rate: {collection_pct}%</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
        st.progress(min(max(collection_pct / 100.0, 0.0), 1.0))

        if recent_payments:
            st.markdown('<div class="section-title">Latest Fee Activity</div>', unsafe_allow_html=True)
            for pay in recent_payments[:3]:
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
