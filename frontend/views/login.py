"""EDUVANCE Login & Account Registration: clean split-screen SaaS interface."""

from __future__ import annotations

import streamlit as st

from frontend.theme import PRIMARY_NAVY, TEXT_MUTED, lucide_icon

# Default local admin accounts for the Tuition Class Enrollment Manager
DEFAULT_USERS: dict[str, dict[str, str]] = {
    "admin": {"password": "admin123", "name": "Shreyas A G", "initials": "SA", "role": "Administrator"},
    "shreyas": {"password": "eduvance123", "name": "Shreyas A G", "initials": "SA", "role": "Administrator"},
}


def _get_users() -> dict[str, dict[str, str]]:
    """Return combined default and session-registered user accounts."""
    if "registered_users" not in st.session_state:
        st.session_state["registered_users"] = {}
    return {**DEFAULT_USERS, **st.session_state["registered_users"]}


def _compute_initials(full_name: str) -> str:
    parts = [p[0].upper() for p in full_name.strip().split() if p]
    if len(parts) >= 2:
        return f"{parts[0]}{parts[1]}"
    return parts[0] if parts else "AD"


def render_login() -> None:
    """Render a clean, minimal split-screen EDUVANCE login and registration page."""
    st.markdown(
        "<style>"
        "section[data-testid='stSidebar']{display:none !important;}"
        "div[data-testid='stMainBlockContainer']{max-width:1040px !important;padding-top:3.5rem !important;}"
        "</style>",
        unsafe_allow_html=True,
    )

    if "auth_mode" not in st.session_state:
        st.session_state["auth_mode"] = "signin"

    users = _get_users()
    left_col, right_col = st.columns([1.05, 1.15], gap="large", vertical_alignment="center")

    with left_col:
        logo_svg = lucide_icon("graduation-cap", size=24, color="#FFFFFF")
        check_svg = lucide_icon("check-circle-2", size=16, color="#818CF8")
        st.markdown(
            f'<div style="background:linear-gradient(160deg,{PRIMARY_NAVY} 0%,#1E293B 100%);'
            f'border-radius:20px;padding:36px 32px;color:#FFFFFF;'
            f'box-shadow:0 16px 40px rgba(23,37,84,0.16);">'
            f'<div style="display:inline-flex;align-items:center;justify-content:center;'
            f'width:48px;height:48px;border-radius:14px;'
            f'background:linear-gradient(135deg,#4F46E5,#6366F1);'
            f'box-shadow:0 6px 16px rgba(99,102,241,0.35);margin-bottom:20px;">{logo_svg}</div>'
            f'<div style="font-size:26px;font-weight:800;letter-spacing:-0.02em;margin-bottom:6px;">EDUVANCE</div>'
            f'<div style="font-size:14px;color:#CBD5E1;line-height:1.5;margin-bottom:28px;">'
            f"Intelligent Tuition Management Platform for admissions, batch capacity, and fee tracking."
            f"</div>"
            f'<div style="display:flex;flex-direction:column;gap:12px;font-size:13.5px;color:#E2E8F0;">'
            f'<div style="display:flex;align-items:center;gap:10px;">{check_svg}<span>Real-time batch seat enforcement</span></div>'
            f'<div style="display:flex;align-items:center;gap:10px;">{check_svg}<span>Instant fee balances & partial receipts</span></div>'
            f'<div style="display:flex;align-items:center;gap:10px;">{check_svg}<span>Interactive analytics & CSV exports</span></div>'
            f"</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    with right_col:
        is_signup = st.session_state["auth_mode"] == "signup"
        heading = "Create your account" if is_signup else "Welcome back"
        sub = (
            "Set up an administrator account in seconds."
            if is_signup
            else "Sign in to open your tuition dashboard."
        )

        st.markdown(
            f'<div style="margin-bottom:14px;">'
            f'<div style="font-size:24px;font-weight:700;color:{PRIMARY_NAVY};letter-spacing:-0.02em;">{heading}</div>'
            f'<div style="font-size:14px;color:{TEXT_MUTED};margin-top:4px;">{sub}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

        if not is_signup:
            with st.form("eduvance_login_form", clear_on_submit=False):
                username = st.text_input("Username", placeholder="admin")
                password = st.text_input("Password", type="password", placeholder="••••••••")
                submitted = st.form_submit_button("Sign In", type="primary", width="stretch")

                if submitted:
                    uname = username.strip().lower()
                    user_rec = users.get(uname)
                    if not uname or not password:
                        st.error("Please enter both username and password.")
                    elif user_rec is None or user_rec["password"] != password:
                        st.error("Invalid username or password.")
                    else:
                        st.session_state["authenticated"] = True
                        st.session_state["current_user"] = user_rec
                        st.session_state["flash_toast"] = f"Welcome back, {user_rec['name']}!"
                        st.rerun()

            b_demo, b_toggle = st.columns(2, gap="small")
            with b_demo:
                if st.button("⚡ Demo Sign In", width="stretch"):
                    st.session_state["authenticated"] = True
                    st.session_state["current_user"] = DEFAULT_USERS["admin"]
                    st.session_state["flash_toast"] = "Signed in as Demo Admin!"
                    st.rerun()
            with b_toggle:
                if st.button("Create Account →", width="stretch"):
                    st.session_state["auth_mode"] = "signup"
                    st.rerun()

            st.caption("Demo: `admin` / `admin123`")
        else:
            with st.form("eduvance_signup_form", clear_on_submit=False):
                full_name = st.text_input("Full Name", placeholder="Priya Nair")
                new_username = st.text_input("Username", placeholder="priya (min 3 characters)")
                new_password = st.text_input("Password", type="password", placeholder="Min 6 characters")
                confirm_password = st.text_input("Confirm Password", type="password", placeholder="Re-enter password")
                create_btn = st.form_submit_button("Create Account", type="primary", width="stretch")

                if create_btn:
                    uname = new_username.strip().lower()
                    cleaned_name = full_name.strip()
                    if not cleaned_name or not uname or not new_password:
                        st.error("Please fill in all fields.")
                    elif " " in uname or len(uname) < 3:
                        st.error("Username must be at least 3 characters with no spaces.")
                    elif uname in users:
                        st.error(f"Username '{uname}' is already taken.")
                    elif len(new_password) < 6:
                        st.error("Password must be at least 6 characters.")
                    elif new_password != confirm_password:
                        st.error("Passwords do not match.")
                    else:
                        new_user = {
                            "password": new_password,
                            "name": cleaned_name,
                            "initials": _compute_initials(cleaned_name),
                            "role": "Administrator",
                        }
                        st.session_state["registered_users"][uname] = new_user
                        st.session_state["authenticated"] = True
                        st.session_state["current_user"] = new_user
                        st.session_state["auth_mode"] = "signin"
                        st.session_state["flash_toast"] = f"Account created! Welcome, {cleaned_name}."
                        st.rerun()

            if st.button("← Back to Sign In", width="stretch"):
                st.session_state["auth_mode"] = "signin"
                st.rerun()
