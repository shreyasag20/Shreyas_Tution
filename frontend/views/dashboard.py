"""Interactive SaaS Dashboard view powered by FastAPI and Plotly."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import APIClientError, TuitionAPIClient
from frontend.theme import (
    NAVY_PRIMARY,
    SKY_ACCENT,
    render_kpi_card,
    render_page_header,
    render_status_badge,
)


def _style_plotly_fig(fig: go.Figure, height: int = 330) -> go.Figure:
    """Apply consistent clean white/navy/sky-blue styling to Plotly charts."""
    fig.update_layout(
        height=height,
        margin=dict(l=16, r=16, t=36, b=16),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#0F172A", size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False, linecolor="#E2E8F0")
    fig.update_yaxes(gridcolor="#F1F5F9", zerolinecolor="#E2E8F0")
    return fig


def _render_status_pie(stats: dict[str, Any]) -> None:
    st.markdown('<div class="section-title">Enrollment Status Distribution</div>', unsafe_allow_html=True)
    data = [
        {"Status": "Enrolled", "Count": stats["enrolled_count"]},
        {"Status": "Completed", "Count": stats["completed_count"]},
        {"Status": "Dropped", "Count": stats["dropped_count"]},
    ]
    if sum(d["Count"] for d in data) == 0:
        st.info("No enrollment records yet.")
        return

    fig = px.pie(
        pd.DataFrame(data),
        names="Status",
        values="Count",
        hole=0.48,
        color="Status",
        color_discrete_map={
            "Enrolled": NAVY_PRIMARY,
            "Completed": "#16A34A",
            "Dropped": "#DC2626",
        },
    )
    fig.update_traces(textposition="inside", textinfo="percent+value")
    st.plotly_chart(_style_plotly_fig(fig), width="stretch")


def _render_subject_bar(stats: dict[str, Any]) -> None:
    st.markdown('<div class="section-title">Subject-wise Enrollment</div>', unsafe_allow_html=True)
    subjects = stats.get("subject_enrollments", [])
    if not subjects:
        st.info("No subject enrollment data yet.")
        return

    df = pd.DataFrame(subjects)
    fig = px.bar(
        df,
        x="subject",
        y=["enrolled_count", "total_enrollments"],
        barmode="group",
        labels={"subject": "Subject", "value": "Students", "variable": "Metric"},
        color_discrete_map={
            "enrolled_count": SKY_ACCENT,
            "total_enrollments": NAVY_PRIMARY,
        },
    )
    fig.for_each_trace(
        lambda t: t.update(
            name="Currently Enrolled" if t.name == "enrolled_count" else "Total Students"
        )
    )
    st.plotly_chart(_style_plotly_fig(fig), width="stretch")


def _render_monthly_admissions_line(stats: dict[str, Any]) -> None:
    st.markdown('<div class="section-title">Monthly Admissions Trend</div>', unsafe_allow_html=True)
    monthly = stats.get("monthly_admissions", [])
    if not monthly:
        st.info("No monthly admission data yet.")
        return

    df = pd.DataFrame(monthly)
    fig = px.line(
        df,
        x="month",
        y="admissions",
        markers=True,
        line_shape="spline",
        labels={"month": "Month", "admissions": "Admissions"},
    )
    fig.update_traces(
        line=dict(color=NAVY_PRIMARY, width=3.5),
        marker=dict(color=SKY_ACCENT, size=10, line=dict(color=NAVY_PRIMARY, width=2)),
        fill="tozeroy",
        fillcolor="rgba(14, 165, 233, 0.10)",
    )
    st.plotly_chart(_style_plotly_fig(fig), width="stretch")


def _render_batch_occupancy_chart(stats: dict[str, Any]) -> None:
    st.markdown('<div class="section-title">Batch Occupancy (Filled vs Available Seats)</div>', unsafe_allow_html=True)
    batches = stats.get("batch_utilization", [])
    if not batches:
        st.info("No batch data configured yet.")
        return

    df = pd.DataFrame(batches)
    fig = go.Figure(
        data=[
            go.Bar(
                name="Filled Seats",
                x=df["batch_name"],
                y=df["enrolled_count"],
                marker_color=NAVY_PRIMARY,
            ),
            go.Bar(
                name="Available Seats",
                x=df["batch_name"],
                y=df["available_seats"],
                marker_color=SKY_ACCENT,
            ),
        ]
    )
    fig.update_layout(barmode="stack", xaxis_title="Batch", yaxis_title="Seats")
    st.plotly_chart(_style_plotly_fig(fig), width="stretch")


def render(client: TuitionAPIClient) -> None:
    render_page_header(
        "Executive Dashboard",
        "Live enrollment KPIs, interactive analytics, batch capacity alerts, and fee collection summary.",
    )

    # Quick Action Navigation Bar
    qa1, qa2, qa3, qa4 = st.columns(4)
    with qa1:
        if st.button("➕ Add Enrollment", type="primary", width="stretch"):
            st.session_state["nav_page"] = "Add Enrollment"
            st.rerun()
    with qa2:
        if st.button("👥 View Enrollments", width="stretch"):
            st.session_state["nav_page"] = "Student Enrollments"
            st.rerun()
    with qa3:
        if st.button("💳 Record Payment", width="stretch"):
            st.session_state["nav_page"] = "Fee Management"
            st.rerun()
    with qa4:
        if st.button("🔄 Refresh Data", width="stretch"):
            st.rerun()

    try:
        with st.spinner("Fetching live dashboard metrics from FastAPI..."):
            stats = client.get_dashboard_stats()
            recent_payments = client.list_payments()[:5]
    except APIClientError as exc:
        st.error(f"Failed to load dashboard data: {exc}")
        return

    # 6 Required KPI Cards (two balanced rows of 3)
    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card(
            "Total Students",
            str(stats["total_enrollments"]),
            "All recorded enrollments",
            icon="👥",
            accent_color=NAVY_PRIMARY,
        )
    with k2:
        render_kpi_card(
            "Currently Enrolled",
            str(stats["enrolled_count"]),
            f"Across {stats['total_batches']} batches",
            icon="🎓",
            accent_color=SKY_ACCENT,
        )
    with k3:
        render_kpi_card(
            "Completed Students",
            str(stats["completed_count"]),
            "Finished course track",
            icon="✅",
            accent_color="#16A34A",
        )

    k4, k5, k6 = st.columns(3)
    with k4:
        render_kpi_card(
            "Dropped Students",
            str(stats["dropped_count"]),
            "Released batch seats",
            icon="📉",
            accent_color="#DC2626",
        )
    with k5:
        render_kpi_card(
            "Total Fee Collected",
            f"₹{stats['total_collected_fees']:,.2f}",
            f"Pending: ₹{stats['total_pending_fees']:,.2f}",
            icon="💰",
            accent_color="#0EA5E9",
        )
    with k6:
        render_kpi_card(
            "Available Batch Seats",
            f"{stats['total_available_seats']} / {stats['total_seat_capacity']}",
            "Open capacity across batches",
            icon="🪑",
            accent_color=NAVY_PRIMARY,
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
                    f"— only **{w['available_seats']}** seat(s) remaining."
                )

    # 4 Interactive Plotly Charts (2x2 grid)
    c1, c2 = st.columns(2, gap="large")
    with c1:
        _render_status_pie(stats)
    with c2:
        _render_subject_bar(stats)

    c3, c4 = st.columns(2, gap="large")
    with c3:
        _render_monthly_admissions_line(stats)
    with c4:
        _render_batch_occupancy_chart(stats)

    # Fee Collection Summary + Recent Activity / Latest Registrations
    col_fee, col_reg = st.columns([1, 1.35], gap="large")

    with col_fee:
        st.markdown('<div class="section-title">Fee Collection Summary</div>', unsafe_allow_html=True)
        expected = stats["total_expected_fees"]
        collected = stats["total_collected_fees"]
        collection_pct = round((collected / expected) * 100, 1) if expected > 0 else 0.0
        st.markdown(
            f"""
            <div class="saas-card">
                <div style="display:flex;justify-content:space-between;margin-bottom:0.45rem;">
                    <span style="color:#64748B;">Expected Fees (Active/Completed)</span>
                    <strong>₹{expected:,.2f}</strong>
                </div>
                <div style="display:flex;justify-content:space-between;margin-bottom:0.45rem;">
                    <span style="color:#64748B;">Collected (Paid + Partial)</span>
                    <strong style="color:#166534;">₹{collected:,.2f}</strong>
                </div>
                <div style="display:flex;justify-content:space-between;margin-bottom:0.45rem;">
                    <span style="color:#64748B;">Pending Balance</span>
                    <strong style="color:#92400E;">₹{stats['total_pending_fees']:,.2f}</strong>
                </div>
                <div style="display:flex;justify-content:space-between;margin-bottom:0.6rem;">
                    <span style="color:#64748B;">Refunded</span>
                    <strong>₹{stats['total_refunded_fees']:,.2f}</strong>
                </div>
                <div style="font-size:0.82rem;color:#0EA5E9;font-weight:600;">
                    Collection Rate: {collection_pct}%
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(min(max(collection_pct / 100.0, 0.0), 1.0))

        st.markdown('<div class="section-title">Recent Fee Activity</div>', unsafe_allow_html=True)
        if not recent_payments:
            st.info("No recent payment activity.")
        else:
            for pay in recent_payments:
                badge = render_status_badge(pay["payment_status"])
                st.markdown(
                    f"""
                    <div class="saas-card" style="padding:0.75rem 1rem;margin-bottom:0.5rem;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <div>
                                <strong>{html.escape(pay.get('student_name') or 'Student')}</strong>
                                <div style="font-size:0.78rem;color:#64748B;">
                                    {html.escape(pay['payment_date'])}
                                </div>
                            </div>
                            <div style="text-align:right;">
                                {badge}
                                <div style="font-size:0.82rem;font-weight:600;margin-top:0.2rem;">
                                    ₹{pay['amount']:,.2f}
                                </div>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with col_reg:
        st.markdown('<div class="section-title">Latest Student Registrations</div>', unsafe_allow_html=True)
        recent = stats.get("recent_enrollments", [])
        if not recent:
            st.info("No student registrations yet.")
        else:
            for item in recent:
                badge = render_status_badge(item["status"])
                st.markdown(
                    f"""
                    <div class="saas-card" style="padding:0.85rem 1.05rem;margin-bottom:0.55rem;">
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.75rem;">
                            <div style="min-width:0;">
                                <strong>#{item['id']} · {html.escape(item['student_name'])}</strong>
                                <div style="font-size:0.82rem;color:#64748B;">
                                    {html.escape(item['subject'])} · {html.escape(item.get('batch_name') or '')}
                                    · 📞 {html.escape(item['phone'])}
                                </div>
                            </div>
                            <div style="text-align:right;white-space:nowrap;flex-shrink:0;">
                                {badge}
                                <div style="font-size:0.8rem;color:#475569;margin-top:0.25rem;">
                                    ₹{item['fee']:,.2f} · {html.escape(item['enrollment_date'])}
                                </div>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
