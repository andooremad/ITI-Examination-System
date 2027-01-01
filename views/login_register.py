"""Login-only view for Students and Instructors (no self-registration).

Accounts are created and passwords reset by Instructors (or initialized via set_passwords.py).
"""

from __future__ import annotations

import streamlit as st

import auth
import db
from views import dynamic, ui


def _render_login() -> None:
    role = st.radio(
        "Account Type",
        ["Student", "Instructor"],
        horizontal=True,
        key="login_role",
    )

    with st.form("login_form"):
        email = st.text_input(
            "Email",
            max_chars=150,
            placeholder="name@example.com",
            icon=":material/mail:",
        )
        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
            icon=":material/lock:",
        )
        submitted = st.form_submit_button(
            "Sign In",
            type="primary",
            use_container_width=True,
            icon=":material/login:",
        )

    if not submitted:
        return

    email_clean = email.strip()
    if not email_clean or not password:
        st.error("Please enter both email and password.")
        return

    try:
        user = (
            db.get_student_by_email(email_clean)
            if role == "Student"
            else db.get_instructor_by_email(email_clean)
        )
    except Exception as exc:
        st.error(f"Database error: {db.format_db_error(exc)}")
        return

    if user is None:
        st.error("Invalid email or password.")
        return

    if auth.is_placeholder_password(user.get("PasswordHash")):
        st.error(
            "This account has not been initialized yet. "
            "Ask your instructor to reset your password."
        )
        return

    if not auth.is_valid_bcrypt_hash(user.get("PasswordHash")):
        st.error(
            "This account does not have a valid password hash. "
            "Run set_passwords.py or ask an instructor to reset your password."
        )
        return

    if user.get("Status") != "Active":
        st.error("This account is currently inactive.")
        return

    if not auth.verify_password(password, user.get("PasswordHash")):
        st.error("Invalid email or password.")
        return

    st.session_state["user"] = {
        "role": role,
        "id": int(user["StudentID"] if role == "Student" else user["InstructorID"]),
        "fname": user["FName"],
        "lname": user["LName"],
        "email": user["Email"],
        "branch_id": int(user["BranchID"]),
        "branch_name": user["BranchName"],
        "track_id": int(user["TrackID"]),
        "track_name": user["TrackName"],
    }
    st.session_state.pop("active_exam_id", None)
    st.session_state.pop("review_exam_id", None)
    st.session_state.pop("last_exam_result", None)
    ui.flash_success(f"Welcome back, {user['FName']}!")
    st.rerun()


def render() -> None:
    ui.show_flashes()

    hero_col, auth_col = st.columns([1.28, 1], gap="large", vertical_alignment="center")

    with hero_col:
        dynamic.render_login_hero(ui.is_dark_mode(), ui.logo_data_uri())

    with auth_col:
        with st.container(border=True):
            st.markdown(
                '<div class="iti-auth-eyebrow">Account Access</div>'
                '<div class="iti-auth-heading">Sign In</div>',
                unsafe_allow_html=True,
            )
            _render_login()
            st.caption(
                "Need an account or forgot your password? Contact your instructor."
            )

        st.caption(
            f"© {ui.APP_NAME} · Switch **Light / Dark** mode from the top-right **⋮** menu → **Settings** → **Theme**."
        )
