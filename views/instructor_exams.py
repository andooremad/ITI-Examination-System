"""Instructor view: Exams, question generation, and grades with dialogs & interactive charts."""

from __future__ import annotations

from datetime import datetime, time, timedelta

import altair as alt
import streamlit as st

import db
from views import dynamic, ui


@st.dialog("Create New Exam", width="large")
def _dlg_create_exam(courses: list[dict], server_time: datetime) -> None:
    c_map = {c["CourseID"]: c["CourseName"] for c in courses}
    default_start = server_time.replace(second=0, microsecond=0)
    default_end = default_start + timedelta(hours=2)
    st.caption(f"Database server time reference: `{server_time}`")

    with st.form("dlg_create_exam_form"):
        col1, col2 = st.columns([2, 1])
        exam_name = col1.text_input("Exam Name", max_chars=100, placeholder="e.g. SQL Midterm Exam")
        course_id = col2.selectbox("Course", list(c_map.keys()), format_func=lambda cid: c_map[cid])

        col3, col4 = st.columns(2)
        start_d = col3.date_input("Start Date", value=default_start.date())
        start_t = col4.time_input("Start Time", value=time(default_start.hour, default_start.minute))

        col5, col6 = st.columns(2)
        end_d = col5.date_input("End Date", value=default_end.date())
        end_t = col6.time_input("End Time", value=time(default_end.hour, default_end.minute))

        if st.form_submit_button("Create Exam", type="primary", use_container_width=True):
            start_dt = datetime.combine(start_d, start_t)
            end_dt = datetime.combine(end_d, end_t)
            try:
                eid = db.create_exam(exam_name, course_id, start_dt, end_dt)
                ui.flash_success(
                    f"Exam #{eid} '{exam_name.strip()}' created. Go to Generate Questions to populate it."
                )
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Delete Exam")
def _dlg_delete_exam(exam: dict) -> None:
    eid = int(exam["ExamID"])
    st.warning(f"Delete exam **#{eid} — {exam['ExamName']}** ({exam['CourseName']})?")
    st.caption("Exams can only be deleted if no student has attempted them.")
    confirm = st.checkbox("Yes, delete this exam permanently.")
    if st.button("Delete Exam", type="primary", use_container_width=True):
        if not confirm:
            st.warning("Please check the confirmation box first.")
        else:
            try:
                db.delete_exam(eid)
                ui.flash_success(f"Exam #{eid} deleted.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


def _tab_exams() -> None:
    try:
        server_time = db.get_server_time()
        courses = db.get_all_courses()
        exams = db.get_all_exams()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    st.caption(f"Database server time (controls exam open/close window): `{server_time}`")

    f1, f2, f3 = st.columns([2, 1.3, 1], vertical_alignment="bottom")
    search = f1.text_input(
        "Search exams",
        placeholder="Exam or course name...",
        icon=":material/search:",
        key="search_exams",
    )
    course_opts = ["All"] + sorted({e["CourseName"] for e in exams})
    course_filter = f2.selectbox("Course", course_opts, key="filter_exam_course")
    if f3.button(
        "Create Exam",
        type="primary",
        icon=":material/add:",
        disabled=not courses,
        use_container_width=True,
    ):
        _dlg_create_exam(courses, server_time)

    if not courses:
        ui.render_empty_state(
            "No Courses Available",
            "Create a course in Structure & Courses before scheduling an exam.",
        )
        return

    filtered = ui.filter_rows(exams, search, ["ExamName", "CourseName", "ExamID"])
    if course_filter != "All":
        filtered = [e for e in filtered if e["CourseName"] == course_filter]

    if filtered:
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        e_map = {e["ExamID"]: e for e in filtered}
        c1, c2 = st.columns([3.5, 1], vertical_alignment="bottom")
        del_id = c1.selectbox(
            "Select exam to delete",
            options=list(e_map.keys()),
            format_func=lambda eid: f"#{eid} — {e_map[eid]['ExamName']} ({e_map[eid]['CourseName']})",
            key="sel_del_exam",
        )
        if c2.button("Delete Exam", icon=":material/delete:", use_container_width=True):
            _dlg_delete_exam(e_map[del_id])
    elif exams:
        ui.render_empty_state("No Matching Exams", "Try clearing your search or course filter.")
    else:
        ui.render_empty_state("No Exams Yet", "Click Create Exam to schedule your first exam.")


def _tab_generate() -> None:
    try:
        exams = db.get_all_exams()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    if not exams:
        ui.render_empty_state("No Exams Available", "Create an exam first in the Exams tab.")
        return

    e_map = {e["ExamID"]: e for e in exams}
    exam_id = st.selectbox(
        "Select Exam",
        options=list(e_map.keys()),
        format_func=lambda eid: (
            f"#{eid} — {e_map[eid]['ExamName']} ({e_map[eid]['CourseName']}, "
            f"{e_map[eid]['QuestionCount']} Qs, {e_map[eid]['TotalPoints']} pts)"
        ),
        key="gen_exam_sel",
    )
    exam = e_map[exam_id]

    try:
        counts = db.get_course_question_counts(int(exam["CourseID"]))
        current_rows = db.get_exam_questions_for_instructor(exam_id)
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    col1, col2, col3 = st.columns(3)
    col1.metric("Valid MCQ", counts["MCQCount"])
    col2.metric("Valid TF", counts["TFCount"])
    col3.metric("Current Exam Points", int(exam["TotalPoints"]))
    st.caption("Counts include only valid questions (MCQ: 4 choices, TF: 2 choices A/B, exactly 1 correct) matching GenerateExam rules.")

    with st.container(border=True):
        st.markdown("#### Random Question Generator")
        with st.form(f"generate_exam_form_{exam_id}"):
            c1, c2 = st.columns(2)
            if counts["MCQCount"] > 0:
                num_mcq = c1.number_input(
                    "Number of MCQ questions",
                    min_value=0,
                    max_value=counts["MCQCount"],
                    value=min(counts["MCQCount"], 3),
                    step=1,
                )
            else:
                num_mcq = c1.number_input(
                    "Number of MCQ questions (none available)",
                    min_value=0,
                    value=0,
                    step=1,
                    disabled=True,
                )
            if counts["TFCount"] > 0:
                num_tf = c2.number_input(
                    "Number of TF questions",
                    min_value=0,
                    max_value=counts["TFCount"],
                    value=min(counts["TFCount"], 2),
                    step=1,
                )
            else:
                num_tf = c2.number_input(
                    "Number of TF questions (none available)",
                    min_value=0,
                    value=0,
                    step=1,
                    disabled=True,
                )
            generate = st.form_submit_button(
                "Generate Random Questions",
                type="primary",
                icon=":material/shuffle:",
                use_container_width=True,
            )

        if generate:
            try:
                result = db.generate_exam_questions(exam_id, int(num_mcq), int(num_tf))
                ui.flash_success(
                    f"Generated {result['QuestionCount']} questions (TotalPoints = {result['TotalPoints']})."
                )
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))

    st.markdown("#### Current Questions in This Exam")
    if not current_rows:
        ui.render_empty_state(
            "No Questions Assigned",
            "Choose MCQ and TF counts above and click Generate Random Questions.",
        )
        return

    grouped: dict[int, dict] = {}
    for r in current_rows:
        qid = int(r["QuestionID"])
        if qid not in grouped:
            grouped[qid] = {
                "Text": r["Text"],
                "Type": r["Type"],
                "Points": r["Points"],
                "Choices": [],
            }
        if r["Label"] is not None:
            grouped[qid]["Choices"].append((r["Label"], r["ChoiceText"], bool(r["IsCorrect"])))

    for idx, (qid, info) in enumerate(grouped.items(), start=1):
        with st.expander(f"Q{idx} (#{qid}) [{info['Type']}, {info['Points']} pts]: {info['Text']}"):
            for lbl, txt, is_correct in info["Choices"]:
                if is_correct:
                    st.markdown(
                        f"- **{lbl}.** {txt} &nbsp; {ui.status_badge('Correct')}",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(f"- **{lbl}.** {txt}")


def _tab_grades() -> None:
    try:
        exams = db.get_all_exams()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    if not exams:
        ui.render_empty_state("No Exams Found", "Create an exam to start tracking student grades.")
        return

    e_map = {e["ExamID"]: e for e in exams}
    exam_id = st.selectbox(
        "Select Exam",
        options=list(e_map.keys()),
        format_func=lambda eid: f"#{eid} — {e_map[eid]['ExamName']} ({e_map[eid]['CourseName']})",
        key="grades_exam_sel",
    )

    try:
        db.record_missed_exams(exam_id=exam_id)
    except Exception:
        pass

    try:
        grades = db.get_exam_grades(exam_id)
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    if not grades:
        ui.render_empty_state(
            "No Students Found",
            "Enroll students in this exam's course from Enrollments & Staff.",
        )
        return

    graded_rows = [g for g in grades if g["SubmissionStatus"] in ("Submitted", "Missed") and g["Grade"] is not None]
    submitted_rows = [g for g in grades if g["SubmissionStatus"] == "Submitted"]
    missed_rows = [g for g in grades if g["SubmissionStatus"] == "Missed"]
    pending_count = sum(1 for g in grades if g["SubmissionStatus"] == "Pending")
    avg_grade = (
        sum(float(g["Grade"]) for g in graded_rows) / len(graded_rows)
        if graded_rows
        else None
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Submitted", len(submitted_rows))
    m2.metric("Missed (0)", len(missed_rows))
    m3.metric("Pending", pending_count)
    m4.metric("Average Grade", f"{avg_grade:.2f}" if avg_grade is not None else "—")

    if graded_rows:
        with st.container(border=True):
            st.markdown("#### Score Distribution")
            dist_data = [
                {
                    "Student": f"{g['FName']} {g['LName']}",
                    "Grade": float(g["Grade"]),
                    "Status": g["SubmissionStatus"],
                    "Percent": (
                        round(float(g["Grade"]) / int(g["TotalPoints"]) * 100, 1)
                        if int(g["TotalPoints"]) > 0
                        else 0.0
                    ),
                }
                for g in graded_rows
            ]
            chart = (
                alt.Chart(alt.Data(values=dist_data))
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#B92B2B")
                .encode(
                    x=alt.X("Student:N", title=None, axis=alt.Axis(labelAngle=-18)),
                    y=alt.Y("Grade:Q", title="Grade (Points)"),
                    tooltip=[
                        alt.Tooltip("Student:N", title="Student"),
                        alt.Tooltip("Status:N", title="Status"),
                        alt.Tooltip("Grade:Q", title="Grade"),
                        alt.Tooltip("Percent:Q", title="Score (%)"),
                    ],
                )
                .properties(height=250)
            )
            st.altair_chart(chart, theme="streamlit", use_container_width=True)

    f1, f2 = st.columns([2, 1])
    search = f1.text_input(
        "Search students",
        placeholder="Name or email...",
        icon=":material/search:",
        key="search_grades",
    )
    status_filter = f2.selectbox(
        "Status",
        ["All", "Upcoming", "Pending", "Submitted", "Missed", "Expired"],
        key="filter_grades_status",
    )

    filtered_grades = ui.filter_rows(grades, search, ["FName", "LName", "Email"])
    if status_filter != "All":
        filtered_grades = [g for g in filtered_grades if g["SubmissionStatus"] == status_filter]

    table_rows = [
        {
            "StudentID": g["StudentID"],
            "Student": f"{g['FName']} {g['LName']}",
            "Email": g["Email"],
            "Status": g["SubmissionStatus"],
            "Grade": float(g["Grade"]) if g["Grade"] is not None else None,
            "TotalPoints": int(g["TotalPoints"]),
            "Percent": (
                f"{(float(g['Grade']) / int(g['TotalPoints']) * 100):.1f}%"
                if g["Grade"] is not None and int(g["TotalPoints"]) > 0
                else "—"
            ),
        }
        for g in filtered_grades
    ]
    if table_rows:
        st.dataframe(table_rows, use_container_width=True, hide_index=True)
    else:
        ui.render_empty_state("No Matching Students", "Adjust your search or status filter.")

    if graded_rows:
        st.markdown("---")
        st.markdown("#### Inspect Student Answers")
        s_map = {
            g["StudentID"]: f"{g['FName']} {g['LName']} ({g['Email']}) — {g['SubmissionStatus']}"
            for g in graded_rows
        }
        sel_sid = st.selectbox(
            "Select Submitted Student",
            options=list(s_map.keys()),
            format_func=lambda sid: s_map[sid],
            key="inspect_student_sel",
        )
        try:
            ans_rows = db.get_student_exam_answers(sel_sid, exam_id)
        except Exception as exc:
            st.error(db.format_db_error(exc))
            return

        correct_cnt = sum(1 for a in ans_rows if a["IsCorrect"])
        wrong_cnt = len(ans_rows) - correct_cnt
        a1, a2 = st.columns(2)
        a1.metric("Correct Answers", correct_cnt)
        a2.metric("Wrong / Unanswered", wrong_cnt)

        display_ans = [
            {
                "QuestionID": a["QuestionID"],
                "Earned": f"{a['EarnedPoints']} / {a['Points']}",
                "Question": a["Text"],
                "StudentAnswer": (
                    f"{a['StudentAnswer']} — {a['StudentAnswerText']}"
                    if a["StudentAnswer"] and a.get("StudentAnswerText") is not None
                    else f"{a['StudentAnswer']}"
                    if a["StudentAnswer"]
                    else "(No answer)"
                ),
                "CorrectAnswer": (
                    f"{a['CorrectLabel']} — {a['CorrectText']}"
                    if a.get("CorrectLabel") and a.get("CorrectText") is not None
                    else f"{a['CorrectLabel'] or 'Not available'}"
                ),
                "Result": "Correct" if a["IsCorrect"] else "Wrong",
            }
            for a in ans_rows
        ]
        st.dataframe(display_ans, use_container_width=True, hide_index=True)


def render() -> None:
    ui.show_flashes()
    dynamic.render_animated_banner(
        eyebrow="Assessment",
        title="Exams & Grades",
        subtitle="Create exams, generate balanced question sets, and review student results.",
        is_dark=ui.is_dark_mode(),
        badge_text="Live Grading",
    )
    tabs = st.tabs([
        ":material/event_note: Exams",
        ":material/shuffle: Generate Questions",
        ":material/analytics: Grades & Answers",
    ])
    with tabs[0]:
        _tab_exams()
    with tabs[1]:
        _tab_generate()
    with tabs[2]:
        _tab_grades()
