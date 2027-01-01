"""Entry point for the ITI Examination System Streamlit app."""

from __future__ import annotations

import streamlit as st

import auth
import db
import views.instructor_exams as instructor_exams
import views.instructor_home as instructor_home
import views.instructor_org as instructor_org
import views.instructor_people as instructor_people
import views.instructor_questions as instructor_questions
import views.login_register as login_register
import views.student_exams as student_exams
from views import ui

st.set_page_config(
    page_title=ui.APP_NAME,
    page_icon=str(ui.LOGO_PATH) if ui.has_logo() else "🎓",
    layout="wide",
)

ui.inject_css()


@st.dialog("Change Password")
def _dlg_change_password(user: dict) -> None:
    st.caption(f"Updating password for **{user['email']}**")
    with st.form("change_password_form"):
        current_pw = st.text_input("Current Password", type="password", icon=":material/lock:")
        new_pw = st.text_input(
            "New Password",
            type="password",
            placeholder="Minimum 6 characters",
            icon=":material/key:",
        )
        confirm_pw = st.text_input(
            "Confirm New Password",
            type="password",
            icon=":material/key:",
        )
        submitted = st.form_submit_button("Update Password", type="primary", use_container_width=True)

    if not submitted:
        return

    if not current_pw or not new_pw:
        st.error("Please fill in all password fields.")
        return
    if len(new_pw) < 6:
        st.error("New password must be at least 6 characters long.")
        return
    if new_pw != confirm_pw:
        st.error("New passwords do not match.")
        return
    if new_pw == current_pw:
        st.error("New password must be different from your current password.")
        return

    try:
        record = (
            db.get_student_by_email(user["email"])
            if user["role"] == "Student"
            else db.get_instructor_by_email(user["email"])
        )
        if record is None:
            st.error("Account not found.")
            return
        old_hash = record.get("PasswordHash")
        if not auth.verify_password(current_pw, old_hash):
            st.error("Current password is incorrect.")
            return

        new_hash = auth.hash_password(new_pw)
        if user["role"] == "Student":
            db.change_student_password(int(user["id"]), old_hash, new_hash)
        else:
            db.change_instructor_password(int(user["id"]), old_hash, new_hash)

        ui.flash_success("Your password has been updated.")
        st.rerun()
    except Exception as exc:
        st.error(db.format_db_error(exc))


def _render_sidebar(user: dict) -> None:
    with st.sidebar:
        ui.render_sidebar_brand()
        ui.render_sidebar_user(user)
        if st.button(
            "Change Password",
            use_container_width=True,
            icon=":material/key:",
        ):
            _dlg_change_password(user)
        if st.button(
            "Sign Out",
            use_container_width=True,
            icon=":material/logout:",
        ):
            for key in list(st.session_state.keys()):
                if key == "user" or key.startswith(
                    ("active_exam", "review_exam", "last_exam_result", "exam_", "_flash_")
                ):
                    st.session_state.pop(key, None)
            st.rerun()
        st.caption("Theme: top-right **⋮** → **Settings** → **Theme**")


def main() -> None:
    user = st.session_state.get("user")
    if not user:
        login_register.render()
        return

    _render_sidebar(user)

    if user["role"] == "Instructor":
        pages = {
            "Overview": [
                st.Page(
                    instructor_home.render,
                    title="Dashboard",
                    icon=":material/dashboard:",
                    url_path="dashboard",
                    default=True,
                ),
            ],
            "Assessment": [
                st.Page(
                    instructor_exams.render,
                    title="Exams & Grades",
                    icon=":material/assignment:",
                    url_path="exams",
                ),
                st.Page(
                    instructor_questions.render,
                    title="Question Bank",
                    icon=":material/quiz:",
                    url_path="questions",
                ),
            ],
            "Administration": [
                st.Page(
                    instructor_people.render,
                    title="Enrollments & Staff",
                    icon=":material/groups:",
                    url_path="people",
                ),
                st.Page(
                    instructor_org.render,
                    title="Structure & Courses",
                    icon=":material/account_tree:",
                    url_path="structure",
                ),
            ],
        }
    else:
        pages = {
            "Student Portal": [
                st.Page(
                    student_exams.render,
                    title="My Exams",
                    icon=":material/school:",
                    url_path="my-exams",
                    default=True,
                ),
            ],
        }

    nav = st.navigation(pages)
    nav.run()


if __name__ == "__main__":
    main()
