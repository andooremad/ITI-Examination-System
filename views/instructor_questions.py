"""Instructor view: Question Bank and Choices (MCQ A-D, TF A-B) with dialogs."""

from __future__ import annotations

import streamlit as st

import db
from views import dynamic, ui


@st.dialog("Add Question", width="large")
def _dlg_add_question(courses: list[dict]) -> None:
    c_map = {c["CourseID"]: c["CourseName"] for c in courses}
    col1, col2, col3 = st.columns([2, 1, 1])
    course_id = col1.selectbox(
        "Course",
        options=list(c_map.keys()),
        format_func=lambda cid: c_map[cid],
        key="dlg_add_q_course",
    )
    qtype = col2.radio("Type", ["MCQ", "TF"], horizontal=True, key="dlg_add_q_type")
    points = col3.number_input("Points", min_value=1, value=1, step=1, key="dlg_add_q_points")

    labels = ["A", "B", "C", "D"] if qtype == "MCQ" else ["A", "B"]

    with st.form("dlg_add_question_form"):
        qtext = st.text_area(
            "Question Text",
            max_chars=200,
            help="Limited to 200 characters to stay compatible with SP_UpdateQuestion.",
        )
        st.markdown("**Choices** (fill all options and mark exactly one correct)")
        choice_texts: dict[str, str] = {}
        for lbl in labels:
            default_txt = (
                "True" if (qtype == "TF" and lbl == "A")
                else "False" if (qtype == "TF" and lbl == "B")
                else ""
            )
            choice_texts[lbl] = st.text_input(
                f"Choice {lbl}",
                value=default_txt,
                max_chars=500,
                key=f"dlg_choice_{qtype}_{lbl}",
            )
        correct_label = st.radio(
            "Correct Answer",
            options=labels,
            horizontal=True,
            key=f"dlg_correct_{qtype}",
        )
        if st.form_submit_button("Create Question", type="primary", use_container_width=True):
            choices = [
                {"Label": lbl, "Text": choice_texts[lbl], "IsCorrect": (lbl == correct_label)}
                for lbl in labels
            ]
            try:
                new_id = db.create_question_with_choices(qtext, qtype, int(points), course_id, choices)
                ui.flash_success(f"Question #{new_id} created with {len(choices)} choices.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Edit Question", width="large")
def _dlg_edit_question(sel_q: dict, courses: list[dict]) -> None:
    qid = int(sel_q["QuestionID"])
    c_map = {c["CourseID"]: c["CourseName"] for c in courses}
    try:
        existing_choices = db.get_choices_by_question(qid)
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    labels = ["A", "B", "C", "D"] if sel_q["Type"] == "MCQ" else ["A", "B"]
    existing_by_lbl = {c["Label"]: c for c in existing_choices}
    current_correct = next((c["Label"] for c in existing_choices if c["IsCorrect"]), labels[0])
    course_ids = list(c_map.keys())
    course_idx = course_ids.index(sel_q["CourseID"]) if sel_q["CourseID"] in course_ids else 0

    with st.form(f"dlg_edit_q_{qid}"):
        col1, col2, col3 = st.columns([2, 1, 1])
        new_course_id = col1.selectbox(
            "Course",
            options=course_ids,
            index=course_idx,
            format_func=lambda cid: c_map[cid],
        )
        col2.text_input("Type (locked)", value=sel_q["Type"], disabled=True)
        new_points = col3.number_input("Points", min_value=1, value=int(sel_q["Points"]), step=1)
        new_text = st.text_area(
            "Question Text",
            value=sel_q["Text"],
            max_chars=200,
            help="SP_UpdateQuestion accepts up to 200 characters.",
        )
        st.markdown("**Choices**")
        choice_texts: dict[str, str] = {}
        for lbl in labels:
            cur_txt = existing_by_lbl[lbl]["Text"] if lbl in existing_by_lbl else ""
            choice_texts[lbl] = st.text_input(f"Choice {lbl}", value=cur_txt, max_chars=500)
        correct_idx = labels.index(current_correct) if current_correct in labels else 0
        correct_label = st.radio("Correct Answer", options=labels, index=correct_idx, horizontal=True)

        if st.form_submit_button("Save Changes", type="primary", use_container_width=True):
            if set(labels) != set(existing_by_lbl.keys()):
                st.error(
                    "This question is missing expected choices in the database; "
                    "cannot update via SP_UpdateChoice."
                )
                return
            updated_choices = [
                {"Label": lbl, "Text": choice_texts[lbl], "IsCorrect": (lbl == correct_label)}
                for lbl in labels
            ]
            try:
                db.update_question_with_choices(
                    qid, new_text, sel_q["Type"], int(new_points), new_course_id, updated_choices
                )
                ui.flash_success(f"Question #{qid} updated.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Delete Question")
def _dlg_delete_question(sel_q: dict) -> None:
    qid = int(sel_q["QuestionID"])
    st.warning(f"Delete question **#{qid}**? (Only succeeds if unused in exams.)")
    st.caption(sel_q["Text"])
    confirm = st.checkbox("Yes, delete this question permanently.")
    if st.button("Delete Question", type="primary", use_container_width=True):
        if not confirm:
            st.warning("Please check the confirmation box first.")
        else:
            try:
                db.delete_question(qid)
                ui.flash_success(f"Question #{qid} deleted.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


def render() -> None:
    ui.show_flashes()
    dynamic.render_animated_banner(
        eyebrow="Assessment",
        title="Question Bank",
        subtitle="Author, search, and maintain MCQ (A–D) and True/False (A–B) questions.",
        is_dark=ui.is_dark_mode(),
        badge_text="Validated",
    )

    try:
        courses = db.get_all_courses()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    if not courses:
        ui.render_empty_state(
            "No Courses Found",
            "Create at least one course in Structure & Courses before adding questions.",
        )
        return

    c_map = {c["CourseID"]: c["CourseName"] for c in courses}

    f1, f2, f3, f4 = st.columns([2, 1.2, 0.9, 1], vertical_alignment="bottom")
    search_q = f1.text_input(
        "Search questions",
        placeholder="Text or ID...",
        icon=":material/search:",
        key="q_list_search",
    )
    selected_course = f2.selectbox(
        "Course",
        options=[0] + list(c_map.keys()),
        format_func=lambda cid: "All Courses" if cid == 0 else c_map[cid],
        key="q_list_filter",
    )
    type_filter = f3.selectbox("Type", ["All", "MCQ", "TF"], key="q_type_filter")
    if f4.button("Add Question", type="primary", icon=":material/add:", use_container_width=True):
        _dlg_add_question(courses)

    try:
        questions = (
            db.get_all_questions()
            if selected_course == 0
            else db.get_questions_by_course(selected_course)
        )
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    if type_filter != "All":
        questions = [q for q in questions if q["Type"] == type_filter]
    questions = ui.filter_rows(questions, search_q, ["Text", "QuestionID"])

    m1, m2, m3 = st.columns(3)
    m1.metric("Matching Questions", len(questions))
    m2.metric("MCQ", sum(1 for q in questions if q["Type"] == "MCQ"))
    m3.metric("True / False", sum(1 for q in questions if q["Type"] == "TF"))

    if not questions:
        ui.render_empty_state(
            "No Questions Found",
            "Adjust your search filters or click Add Question to create a new question.",
        )
        return

    display_rows = [
        {
            "QuestionID": q["QuestionID"],
            "Course": c_map.get(q["CourseID"], str(q["CourseID"])),
            "Type": q["Type"],
            "Points": q["Points"],
            "Text": q["Text"],
        }
        for q in questions
    ]
    st.dataframe(display_rows, use_container_width=True, hide_index=True)

    q_map = {q["QuestionID"]: q for q in questions}
    c_sel, c_edit, c_del = st.columns([2.8, 1, 1], vertical_alignment="bottom")
    inspect_id = c_sel.selectbox(
        "Inspect or manage question",
        options=list(q_map.keys()),
        format_func=lambda qid: f"#{qid} [{q_map[qid]['Type']}, {q_map[qid]['Points']} pts] {q_map[qid]['Text'][:65]}",
        key="q_inspect_id",
    )
    if c_edit.button("Edit", icon=":material/edit:", use_container_width=True):
        _dlg_edit_question(q_map[inspect_id], courses)
    if c_del.button("Delete", icon=":material/delete:", use_container_width=True):
        _dlg_delete_question(q_map[inspect_id])

    try:
        choices = db.get_choices_by_question(inspect_id)
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    with st.container(border=True):
        sel_q = q_map[inspect_id]
        st.markdown(
            f"{ui.status_badge(sel_q['Type'])} &nbsp; **Q#{inspect_id}** · {c_map.get(sel_q['CourseID'], '')} · **{sel_q['Points']} pts**",
            unsafe_allow_html=True,
        )
        st.markdown(f"#### {sel_q['Text']}")
        if not choices:
            st.warning("This question has no choices.")
        else:
            for ch in choices:
                if ch["IsCorrect"]:
                    st.markdown(f"- **{ch['Label']}.** {ch['Text']} &nbsp; {ui.status_badge('Correct')}", unsafe_allow_html=True)
                else:
                    st.markdown(f"- **{ch['Label']}.** {ch['Text']}")
