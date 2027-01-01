"""Instructor view: Enrollments, course assignments, user creation, and password resets."""

from __future__ import annotations

import re
from datetime import date, timedelta

import streamlit as st

import auth
import db
from views import dynamic, ui

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _load_branch_track_map() -> dict[int, dict]:
    links = db.get_all_branch_tracks()
    grouped: dict[int, dict] = {}
    for row in links:
        bid = int(row["BranchID"])
        if bid not in grouped:
            grouped[bid] = {"name": row["BranchName"], "tracks": []}
        grouped[bid]["tracks"].append((int(row["TrackID"]), row["TrackName"]))
    return grouped


@st.dialog("Add New User", width="large")
def _dlg_add_user() -> None:
    role = st.radio("User Role", ["Student", "Instructor"], horizontal=True, key="add_user_role")
    try:
        bt_map = _load_branch_track_map()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    if not bt_map:
        st.warning("Add at least one Branch, Track, and Branch–Track link first.")
        return

    cb, ct = st.columns(2)
    bid = cb.selectbox(
        "Branch",
        options=list(bt_map.keys()),
        format_func=lambda x: bt_map[x]["name"],
        key="add_user_branch",
    )
    track_opts = bt_map[bid]["tracks"]
    tid = ct.selectbox(
        "Track",
        options=[t[0] for t in track_opts],
        format_func=lambda x: dict(track_opts)[x],
        key="add_user_track",
    )

    max_dob = date.today() - timedelta(days=1)
    with st.form("dlg_add_user_form"):
        c1, c2 = st.columns(2)
        fname = c1.text_input("First Name", max_chars=50)
        lname = c2.text_input("Last Name", max_chars=50)
        email = st.text_input("Email", max_chars=150, icon=":material/mail:")

        dob: date | None = None
        phone: str | None = None
        if role == "Student":
            dob = st.date_input(
                "Date of Birth",
                value=date(2002, 1, 1),
                min_value=date(1940, 1, 1),
                max_value=max_dob,
            )
        else:
            phone = st.text_input("Phone (optional)", max_chars=20)

        custom_pw = st.text_input(
            "Initial Password (leave empty to auto-generate)",
            type="password",
            icon=":material/key:",
        )
        submitted = st.form_submit_button(
            f"Create {role}",
            type="primary",
            use_container_width=True,
        )

    if not submitted:
        return

    fname_c, lname_c, email_c = fname.strip(), lname.strip(), email.strip()
    if not fname_c or not lname_c:
        st.error("First name and last name are required.")
        return
    if not EMAIL_RE.match(email_c):
        st.error("Please enter a valid email address.")
        return
    if custom_pw and len(custom_pw) < 6:
        st.error("Password must be at least 6 characters long.")
        return

    plain_pw = custom_pw if custom_pw else auth.generate_random_password(12)
    try:
        pw_hash = auth.hash_password(plain_pw)
        if role == "Student":
            assert dob is not None
            db.add_student(fname_c, lname_c, email_c, dob, pw_hash, bid, tid)
        else:
            db.add_instructor(fname_c, lname_c, email_c, pw_hash, bid, tid, phone)
        st.session_state["_new_cred_notice"] = {
            "Role": role,
            "Email": email_c,
            "Password": plain_pw,
        }
        ui.flash_success(f"{role} account created for {email_c}.")
        st.rerun()
    except Exception as exc:
        st.error(db.format_db_error(exc))


@st.dialog("Reset User Password")
def _dlg_reset_password(role: str, user_id: int, full_name: str, email: str) -> None:
    st.warning(f"Reset password for **{full_name}** ({role}, `{email}`)?")
    with st.form("dlg_reset_pw_form"):
        custom_pw = st.text_input(
            "New Password (leave empty to auto-generate)",
            type="password",
            icon=":material/key:",
        )
        confirm = st.checkbox("Yes, overwrite the existing password.")
        submitted = st.form_submit_button("Reset Password", type="primary", use_container_width=True)

    if not submitted:
        return
    if not confirm:
        st.warning("Please check the confirmation box first.")
        return
    if custom_pw and len(custom_pw) < 6:
        st.error("New password must be at least 6 characters long.")
        return

    plain_pw = custom_pw if custom_pw else auth.generate_random_password(12)
    try:
        pw_hash = auth.hash_password(plain_pw)
        if role == "Student":
            db.reset_student_password(user_id, pw_hash)
        else:
            db.reset_instructor_password(user_id, pw_hash)
        st.session_state["_new_cred_notice"] = {
            "Role": role,
            "Email": email,
            "Password": plain_pw,
        }
        ui.flash_success(f"Password reset for {email}.")
        st.rerun()
    except Exception as exc:
        st.error(db.format_db_error(exc))


@st.dialog("Enroll Student in Course")
def _dlg_enroll_student(students: list[dict], courses: list[dict]) -> None:
    s_map = {s["StudentID"]: f"{s['FName']} {s['LName']} ({s['Email']})" for s in students}
    c_map = {c["CourseID"]: c["CourseName"] for c in courses}
    with st.form("dlg_enroll_form"):
        sid = st.selectbox("Student", list(s_map.keys()), format_func=lambda x: s_map[x])
        cid = st.selectbox("Course", list(c_map.keys()), format_func=lambda x: c_map[x])
        if st.form_submit_button("Enroll Student", type="primary", use_container_width=True):
            try:
                db.enroll_student_in_course(sid, cid)
                ui.flash_success(f"Student enrolled in '{c_map[cid]}'.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Unenroll Student")
def _dlg_unenroll_student(row: dict) -> None:
    st.warning(f"Remove **{row['StudentName']}** from course **{row['CourseName']}**?")
    confirm = st.checkbox("Yes, unenroll this student.")
    if st.button("Unenroll Student", type="primary", use_container_width=True):
        if not confirm:
            st.warning("Please check the confirmation box first.")
        else:
            try:
                db.unenroll_student_from_course(int(row["StudentID"]), int(row["CourseID"]))
                ui.flash_success("Student unenrolled.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Assign Instructor to Course")
def _dlg_assign_instructor(instructors: list[dict], courses: list[dict]) -> None:
    i_map = {
        i["InstructorID"]: f"{i['FName']} {i['LName']} ({i['Email']})" for i in instructors
    }
    c_map = {c["CourseID"]: c["CourseName"] for c in courses}
    with st.form("dlg_assign_form"):
        iid = st.selectbox("Instructor", list(i_map.keys()), format_func=lambda x: i_map[x])
        cid = st.selectbox("Course", list(c_map.keys()), format_func=lambda x: c_map[x])
        if st.form_submit_button("Assign Course", type="primary", use_container_width=True):
            try:
                db.assign_instructor_to_course(iid, cid)
                ui.flash_success(f"Instructor assigned to '{c_map[cid]}'.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Unassign Instructor")
def _dlg_unassign_instructor(row: dict) -> None:
    st.warning(f"Remove **{row['InstructorName']}** from course **{row['CourseName']}**?")
    confirm = st.checkbox("Yes, unassign this instructor.")
    if st.button("Unassign Course", type="primary", use_container_width=True):
        if not confirm:
            st.warning("Please check the confirmation box first.")
        else:
            try:
                db.unassign_instructor_from_course(int(row["InstructorID"]), int(row["CourseID"]))
                ui.flash_success("Instructor unassigned.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


def _tab_enroll_students() -> None:
    try:
        students = db.get_all_students()
        courses = db.get_all_courses()
        enrollments = db.get_student_enrollments()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    f1, f2, f3 = st.columns([2, 1.3, 1], vertical_alignment="bottom")
    search = f1.text_input(
        "Search enrollments",
        placeholder="Student name, email, or course...",
        icon=":material/search:",
        key="search_enr",
    )
    course_opts = ["All"] + sorted({r["CourseName"] for r in enrollments})
    course_filter = f2.selectbox("Course", course_opts, key="filter_enr_course")
    can_enroll = bool(students and courses)
    if f3.button(
        "Enroll Student",
        type="primary",
        icon=":material/person_add:",
        disabled=not can_enroll,
        use_container_width=True,
    ):
        _dlg_enroll_student(students, courses)

    filtered = ui.filter_rows(enrollments, search, ["StudentName", "Email", "CourseName"])
    if course_filter != "All":
        filtered = [r for r in filtered if r["CourseName"] == course_filter]

    if filtered:
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        row_map = {(r["StudentID"], r["CourseID"]): r for r in filtered}
        c1, c2 = st.columns([3.5, 1], vertical_alignment="bottom")
        chosen = c1.selectbox(
            "Select enrollment to remove",
            options=list(row_map.keys()),
            format_func=lambda p: f"{row_map[p]['StudentName']} — {row_map[p]['CourseName']}",
            key="sel_unenroll",
        )
        if c2.button("Unenroll", icon=":material/person_remove:", use_container_width=True):
            _dlg_unenroll_student(row_map[chosen])
    elif enrollments:
        ui.render_empty_state("No Matching Enrollments", "Try clearing your search or course filter.")
    else:
        ui.render_empty_state(
            "No Student Enrollments Yet",
            "Click Enroll Student to assign a student to a course.",
        )


def _tab_assign_instructors() -> None:
    try:
        instructors = db.get_all_instructors()
        courses = db.get_all_courses()
        assignments = db.get_instructor_courses()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    f1, f2, f3 = st.columns([2, 1.3, 1], vertical_alignment="bottom")
    search = f1.text_input(
        "Search assignments",
        placeholder="Instructor name, email, or course...",
        icon=":material/search:",
        key="search_asg",
    )
    course_opts = ["All"] + sorted({r["CourseName"] for r in assignments})
    course_filter = f2.selectbox("Course", course_opts, key="filter_asg_course")
    can_assign = bool(instructors and courses)
    if f3.button(
        "Assign Course",
        type="primary",
        icon=":material/assignment_ind:",
        disabled=not can_assign,
        use_container_width=True,
    ):
        _dlg_assign_instructor(instructors, courses)

    filtered = ui.filter_rows(assignments, search, ["InstructorName", "Email", "CourseName"])
    if course_filter != "All":
        filtered = [r for r in filtered if r["CourseName"] == course_filter]

    if filtered:
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        row_map = {(r["InstructorID"], r["CourseID"]): r for r in filtered}
        c1, c2 = st.columns([3.5, 1], vertical_alignment="bottom")
        chosen = c1.selectbox(
            "Select assignment to remove",
            options=list(row_map.keys()),
            format_func=lambda p: f"{row_map[p]['InstructorName']} — {row_map[p]['CourseName']}",
            key="sel_unassign",
        )
        if c2.button("Unassign", icon=":material/link_off:", use_container_width=True):
            _dlg_unassign_instructor(row_map[chosen])
    elif assignments:
        ui.render_empty_state("No Matching Assignments", "Try clearing your search or course filter.")
    else:
        ui.render_empty_state(
            "No Course Assignments Yet",
            "Click Assign Course to assign an instructor to a course.",
        )


def _tab_users() -> None:
    try:
        students = db.get_all_students()
        instructors = db.get_all_instructors()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    cred = st.session_state.get("_new_cred_notice")
    if cred:
        with st.container(border=True):
            st.success(
                f"Share these credentials with the **{cred['Role']}** (shown only once):"
            )
            st.code(f"Email: {cred['Email']}\nPassword: {cred['Password']}", language="text")
            if st.button("Dismiss Credentials Notice"):
                st.session_state.pop("_new_cred_notice", None)
                st.rerun()

    top1, top2 = st.columns([3, 1], vertical_alignment="bottom")
    top1.markdown("#### Students")
    if top2.button("Add User", type="primary", icon=":material/person_add:", use_container_width=True):
        _dlg_add_user()

    if students:
        s_search = st.text_input(
            "Search students",
            placeholder="Name, email, branch, or track...",
            icon=":material/search:",
            key="dir_s_search",
        )
        s_filtered = ui.filter_rows(
            students, s_search, ["FName", "LName", "Email", "BranchName", "TrackName"]
        )
        if s_filtered:
            st.dataframe(s_filtered, use_container_width=True, hide_index=True)
            s_map = {s["StudentID"]: s for s in s_filtered}
            sc1, sc2 = st.columns([3.2, 1], vertical_alignment="bottom")
            sel_sid = sc1.selectbox(
                "Select student to reset password",
                options=list(s_map.keys()),
                format_func=lambda sid: f"{s_map[sid]['FName']} {s_map[sid]['LName']} ({s_map[sid]['Email']})",
                key="sel_reset_student",
            )
            if sc2.button("Reset Password", icon=":material/key:", key="btn_reset_student", use_container_width=True):
                s = s_map[sel_sid]
                _dlg_reset_password("Student", int(sel_sid), f"{s['FName']} {s['LName']}", s["Email"])
        else:
            ui.render_empty_state("No Matching Students", "Try a different search keyword.")
    else:
        ui.render_empty_state("No Students Registered", "Click Add User to create a student account.")

    st.markdown("---")
    st.markdown("#### Instructors")
    if instructors:
        i_search = st.text_input(
            "Search instructors",
            placeholder="Name, email, branch, or track...",
            icon=":material/search:",
            key="dir_i_search",
        )
        i_filtered = ui.filter_rows(
            instructors, i_search, ["FName", "LName", "Email", "BranchName", "TrackName"]
        )
        if i_filtered:
            st.dataframe(i_filtered, use_container_width=True, hide_index=True)
            i_map = {i["InstructorID"]: i for i in i_filtered}
            ic1, ic2 = st.columns([3.2, 1], vertical_alignment="bottom")
            sel_iid = ic1.selectbox(
                "Select instructor to reset password",
                options=list(i_map.keys()),
                format_func=lambda iid: f"{i_map[iid]['FName']} {i_map[iid]['LName']} ({i_map[iid]['Email']})",
                key="sel_reset_inst",
            )
            if ic2.button("Reset Password", icon=":material/key:", key="btn_reset_inst", use_container_width=True):
                i = i_map[sel_iid]
                _dlg_reset_password("Instructor", int(sel_iid), f"{i['FName']} {i['LName']}", i["Email"])
        else:
            ui.render_empty_state("No Matching Instructors", "Try a different search keyword.")
    else:
        ui.render_empty_state("No Instructors Registered", "Click Add User to create an instructor account.")


def render() -> None:
    ui.show_flashes()
    dynamic.render_animated_banner(
        eyebrow="Administration",
        title="Enrollments & Staff",
        subtitle="Add users, reset passwords, enroll students, and assign instructors.",
        is_dark=ui.is_dark_mode(),
        badge_text="Accounts",
    )
    tabs = st.tabs([
        ":material/manage_accounts: Users & Passwords",
        ":material/school: Student Enrollments",
        ":material/badge: Instructor Assignments",
    ])
    with tabs[0]:
        _tab_users()
    with tabs[1]:
        _tab_enroll_students()
    with tabs[2]:
        _tab_assign_instructors()
