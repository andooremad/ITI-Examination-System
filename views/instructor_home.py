"""Instructor home dashboard: metric cards, interactive Altair charts, and exam overview."""

from __future__ import annotations

import altair as alt
import streamlit as st

import db
from views import dynamic, ui


def _exam_window_status(exam: dict, server_time) -> str:
    if server_time < exam["StartDate"]:
        return "Upcoming"
    if server_time > exam["EndDate"]:
        return "Closed"
    return "Open"


def render() -> None:
    user = st.session_state["user"]
    ui.show_flashes()
    is_dark = ui.is_dark_mode()
    dynamic.render_animated_banner(
        eyebrow="Instructor Overview",
        title="Dashboard",
        subtitle=f"Welcome back, {user['fname']} {user['lname']} · {user['branch_name']} / {user['track_name']}",
        is_dark=is_dark,
        badge_text="Live Analytics",
    )

    try:
        db.record_missed_exams()
    except Exception:
        pass

    try:
        server_time = db.get_server_time()
        students = db.get_all_students()
        courses = db.get_all_courses()
        questions = db.get_all_questions()
        exams = db.get_all_exams()
    except Exception as exc:
        st.error(f"Could not load dashboard data: {db.format_db_error(exc)}")
        return

    st.caption(f"Database server time: `{server_time}`")

    open_exams = sum(1 for e in exams if _exam_window_status(e, server_time) == "Open")
    total_subs = sum(int(e.get("SubmissionCount") or 0) for e in exams)
    dynamic.render_kpi_cards(
        [
            {"label": "Students", "value": len(students), "sub": "Registered learners"},
            {"label": "Courses", "value": len(courses), "sub": "Active curriculum"},
            {"label": "Questions", "value": len(questions), "sub": "Question bank"},
            {"label": "Exams", "value": len(exams), "sub": f"{open_exams} open · {total_subs} graded"},
        ],
        is_dark=is_dark,
    )

    st.write("")

    # Build chart datasets from existing db.py functions
    grade_rows: list[dict] = []
    status_counts = {"Open": 0, "Upcoming": 0, "Closed": 0}
    for exam in exams:
        status = _exam_window_status(exam, server_time)
        status_counts[status] = status_counts.get(status, 0) + 1
        if int(exam.get("SubmissionCount") or 0) <= 0:
            continue
        try:
            grades = db.get_exam_grades(int(exam["ExamID"]))
        except Exception:
            continue
        submitted = [float(g["Grade"]) for g in grades if g["Grade"] is not None]
        if not submitted:
            continue
        avg_pts = round(sum(submitted) / len(submitted), 2)
        total_pts = int(exam["TotalPoints"])
        avg_pct = round(avg_pts / total_pts * 100, 1) if total_pts > 0 else 0.0
        grade_rows.append(
            {
                "Exam": f"{exam['ExamName']} (#{exam['ExamID']})",
                "Course": exam["CourseName"],
                "Submissions": len(submitted),
                "AvgGrade": avg_pts,
                "TotalPoints": total_pts,
                "AvgPercent": avg_pct,
            }
        )

    left_col, right_col = st.columns([1.85, 1], gap="large")

    with left_col:
        with st.container(border=True):
            st.markdown("#### Average Grade per Exam")
            if grade_rows:
                mode = st.radio(
                    "Metric",
                    ["Average Score (%)", "Average Grade (Points)"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key="dash_chart_mode",
                )
                y_field = "AvgPercent:Q" if mode == "Average Score (%)" else "AvgGrade:Q"
                y_title = "Average (%)" if mode == "Average Score (%)" else "Average Points"

                bar_chart = (
                    alt.Chart(alt.Data(values=grade_rows))
                    .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#B92B2B")
                    .encode(
                        x=alt.X("Exam:N", title=None, axis=alt.Axis(labelAngle=-18)),
                        y=alt.Y(y_field, title=y_title),
                        tooltip=[
                            alt.Tooltip("Exam:N", title="Exam"),
                            alt.Tooltip("Course:N", title="Course"),
                            alt.Tooltip("Submissions:Q", title="Submissions"),
                            alt.Tooltip("AvgGrade:Q", title="Avg Grade"),
                            alt.Tooltip("TotalPoints:Q", title="Total Points"),
                            alt.Tooltip("AvgPercent:Q", title="Avg (%)"),
                        ],
                    )
                    .properties(height=290)
                )
                st.altair_chart(bar_chart, theme="streamlit", use_container_width=True)
            else:
                ui.render_empty_state(
                    "No Submissions Yet",
                    "Average grade charts will appear once students submit their exams.",
                )

    with right_col:
        with st.container(border=True):
            st.markdown("#### Exams by Window Status")
            if exams:
                status_data = [
                    {"Status": k, "Count": v}
                    for k, v in status_counts.items()
                    if v > 0
                ]
                donut = (
                    alt.Chart(alt.Data(values=status_data))
                    .mark_arc(innerRadius=52, cornerRadius=5)
                    .encode(
                        theta=alt.Theta("Count:Q"),
                        color=alt.Color(
                            "Status:N",
                            scale=alt.Scale(
                                domain=["Open", "Upcoming", "Closed"],
                                range=["#2EA05F", "#C98A1A", "#C92A2A"],
                            ),
                            legend=alt.Legend(orient="bottom"),
                        ),
                        tooltip=[
                            alt.Tooltip("Status:N", title="Status"),
                            alt.Tooltip("Count:Q", title="Exams"),
                        ],
                    )
                    .properties(height=290)
                )
                st.altair_chart(donut, theme="streamlit", use_container_width=True)
            else:
                ui.render_empty_state(
                    "No Exams Scheduled",
                    "Create an exam from Exams & Grades to see its status here.",
                )

    st.write("")
    with st.container(border=True):
        st.markdown("#### Exam Schedule Overview")
        if not exams:
            ui.render_empty_state(
                "No Exams Created Yet",
                "Open Exams & Grades from the sidebar to create and generate your first exam.",
            )
            return

        search = st.text_input(
            "Search schedule",
            placeholder="Filter by exam or course name...",
            icon=":material/search:",
            key="dash_search_exams",
        )
        overview_rows = [
            {
                "ExamID": e["ExamID"],
                "Exam": e["ExamName"],
                "Course": e["CourseName"],
                "Status": _exam_window_status(e, server_time),
                "Questions": int(e["QuestionCount"]),
                "TotalPoints": int(e["TotalPoints"]),
                "Submissions": int(e["SubmissionCount"]),
                "StartDate": e["StartDate"],
                "EndDate": e["EndDate"],
            }
            for e in exams
        ]
        filtered = ui.filter_rows(overview_rows, search, ["Exam", "Course", "Status"])
        if filtered:
            st.dataframe(filtered, use_container_width=True, hide_index=True)
        else:
            ui.render_empty_state("No Matching Exams", "Try a different search term.")
