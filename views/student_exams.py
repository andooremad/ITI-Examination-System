"""Student portal: My Exams, live countdown with auto-submit, hidden pre-EndDate results, and review."""

from __future__ import annotations

import time
from datetime import datetime, timedelta

import streamlit as st

import db
from views import dynamic, ui

PASS_THRESHOLD = 0.50
# Trigger auto-submit at the final second (checked against SQL Server time before submitting)
# because SubmitAnswers rejects SYSDATETIME() > EndDate.
AUTO_SUBMIT_VERIFY_WINDOW = 1.0


def _format_remaining(seconds_left: float) -> str:
    """Format seconds left as HH:MM:SS (or Dd HH:MM:SS)."""
    total_sec = max(0, int(seconds_left))
    days, rem = divmod(total_sec, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    if days > 0:
        return f"{days}d {hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _clear_exam_state(exam_id: int) -> None:
    """Clear session state entries for an active exam."""
    for prefix in (
        "exam_answers_",
        "exam_draft_loaded_",
        "exam_save_status_",
        "exam_q_idx_",
        "exam_review_",
        "exam_time_anchor_",
        "exam_autosubmitting_",
    ):
        st.session_state.pop(f"{prefix}{exam_id}", None)
    for k in [key for key in st.session_state.keys() if key.startswith(f"q_radio_{exam_id}_")]:
        st.session_state.pop(k, None)
    st.session_state.pop("active_exam_id", None)


def _collect_latest_answers(exam_id: int) -> dict[int, str | None]:
    """Combine persisted answer dict with any live radio widget values to prevent races."""
    merged: dict[int, str | None] = {
        int(k): v for k, v in st.session_state.get(f"exam_answers_{exam_id}", {}).items()
    }
    prefix = f"q_radio_{exam_id}_"
    for key, val in st.session_state.items():
        if key.startswith(prefix):
            qid_str = key[len(prefix):]
            if qid_str.isdigit():
                merged[int(qid_str)] = val
    return merged


def _perform_submit(student_id: int, exam: dict, answers: dict[int, str | None], auto: bool = False) -> None:
    """Finalize and grade an exam idempotently via db.py without exposing scores before EndDate."""
    exam_id = int(exam["ExamID"])
    result = db.submit_and_correct_exam(student_id, exam_id, answers, is_auto_submit=auto)
    st.session_state["last_exam_result"] = {
        "ExamName": exam["ExamName"],
        "EndDate": result["EndDate"],
        "ResultsVisible": bool(result["ResultsVisible"]),
        "Grade": result["Grade"],
        "TotalPoints": result["TotalPoints"],
        "AutoSubmitted": auto,
    }
    _clear_exam_state(exam_id)


def _render_submission_notice(result: dict) -> None:
    """Show confirmation after submission; hide grade, score, and balloons before EndDate."""
    prefix = "Time ended — your exam was automatically submitted." if result.get("AutoSubmitted") else "Your exam has been submitted!"

    if not result.get("ResultsVisible"):
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="iti-score-box">
                    <div>{ui.status_badge('Submitted')}</div>
                    <h3 style="margin:0.55rem 0 0.25rem 0;">{result['ExamName']}</h3>
                    <div style="opacity:0.85;font-weight:700;">{prefix}</div>
                    <div style="opacity:0.74;font-size:0.9rem;margin-top:0.4rem;">
                        Results and answer review will be available after the exam ends at <strong>{result['EndDate']}</strong>.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Dismiss Notice", key="dismiss_result_btn", icon=":material/close:"):
                st.session_state.pop("last_exam_result", None)
                st.rerun()
        return

    # Only reached when SQL Server time > EndDate
    total = int(result["TotalPoints"])
    grade = float(result["Grade"])
    ratio = min(max(grade / total, 0.0), 1.0) if total > 0 else 0.0
    pct = ratio * 100.0

    with st.container(border=True):
        st.markdown(
            f"""
            <div class="iti-score-box">
                <div>{ui.status_badge('Submitted')}</div>
                <h3 style="margin:0.55rem 0 0.25rem 0;">{result['ExamName']}</h3>
                <div class="iti-score-big">{grade:.2f} / {total}</div>
                <div style="opacity:0.8;font-weight:700;">Final Score: {pct:.1f}%</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(ratio, text=f"Score: {pct:.1f}%")
        if st.button("Dismiss Score Summary", key="dismiss_result_btn", icon=":material/close:"):
            st.session_state.pop("last_exam_result", None)
            st.rerun()


def _make_live_timer_fragment(student_id: int, exam: dict):
    """Create a 1-second refreshing countdown fragment that auto-submits before EndDate."""
    exam_id = int(exam["ExamID"])
    end_date: datetime = exam["EndDate"]
    anchor_key = f"exam_time_anchor_{exam_id}"

    def _popup_html(css_cls: str, clock_txt: str, note_txt: str) -> str:
        theme_cls = "iti-timer-popup-dark" if ui.is_dark_mode() else "iti-timer-popup-light"
        return (
            f'<div class="iti-timer-popup {theme_cls} {css_cls}">'
            f'<div><div class="iti-timer-head"><span class="iti-timer-dot"></span>Time Remaining</div>'
            f'<div class="iti-timer-clock">{clock_txt}</div></div>'
            f'<div class="iti-timer-note">{note_txt}</div>'
            f"</div>"
        )

    @st.fragment(run_every=1)
    def _timer() -> None:
        base_end_date, base_server_time, base_mono = st.session_state[anchor_key]
        approx_now = base_server_time + timedelta(seconds=(time.monotonic() - base_mono))
        seconds_left = (base_end_date - approx_now).total_seconds()
        formatted = _format_remaining(seconds_left)

        if seconds_left <= AUTO_SUBMIT_VERIFY_WINDOW:
            # Double-check actual SQL Server time before ever auto-submitting
            try:
                real_now = db.get_server_time()
            except Exception as exc:
                st.markdown(
                    _popup_html("iti-timer-low", formatted, f"Checking server time... ({db.format_db_error(exc)})"),
                    unsafe_allow_html=True,
                )
                return

            real_left = (end_date - real_now).total_seconds()
            if real_left > AUTO_SUBMIT_VERIFY_WINDOW:
                # Local estimate drifted or EndDate was extended — re-anchor and keep going!
                st.session_state[anchor_key] = (end_date, real_now, time.monotonic())
                formatted = _format_remaining(real_left)
                seconds_left = real_left
            else:
                st.markdown(
                    _popup_html("iti-timer-low", "00:00:00", "Submitting exam at EndDate..."),
                    unsafe_allow_html=True,
                )
                guard_key = f"exam_autosubmitting_{exam_id}"
                if not st.session_state.get(guard_key):
                    st.session_state[guard_key] = True
                    latest_answers = _collect_latest_answers(exam_id)
                    try:
                        _perform_submit(student_id, exam, latest_answers, auto=True)
                        ui.flash_success("Exam reached EndDate — your saved answers were automatically submitted.")
                    except Exception as exc:
                        ui.flash_error(f"Auto-submit could not complete: {db.format_db_error(exc)}")
                        _clear_exam_state(exam_id)
                    st.rerun(scope="app")
                return

        if seconds_left <= 60:
            css_cls = "iti-timer-low"
            note = "Final minute — auto-submits at EndDate"
        elif seconds_left <= 300:
            css_cls = "iti-timer-warn"
            note = "Less than 5 minutes left"
        else:
            css_cls = "iti-timer-ok"
            note = f"Ends {end_date.strftime('%H:%M:%S')} (UTC)"

        st.markdown(
            _popup_html(css_cls, formatted, note),
            unsafe_allow_html=True,
        )

    return _timer


def _render_review(student_id: int, exam_id: int) -> None:
    """Display full answer review after EndDate (enforced by SQL Server procedure)."""
    try:
        review = db.get_student_exam_review(exam_id, student_id)
    except Exception as exc:
        ui.render_page_header(eyebrow="Exam Review", title="Review Unavailable")
        st.error(db.format_db_error(exc))
        if st.button("← Back to My Exams", icon=":material/arrow_back:"):
            st.session_state.pop("review_exam_id", None)
            st.rerun()
        return

    summary = review["Summary"]
    items = review["Items"]
    total = int(summary["TotalPoints"])
    grade = float(summary["Grade"])
    ratio = min(max(grade / total, 0.0), 1.0) if total > 0 else 0.0
    pct = ratio * 100.0
    passed = total > 0 and ratio >= PASS_THRESHOLD

    # Celebrate ONCE only after EndDate if student passed
    cel_key = f"celebrated_exam_{exam_id}"
    should_celebrate = passed and not st.session_state.get(cel_key)
    if should_celebrate:
        st.balloons()
        st.session_state[cel_key] = True

    dynamic.render_animated_banner(
        eyebrow=f"Answer Review · {summary['CourseName']}",
        title=summary["ExamName"],
        subtitle=f"Exam ended at {summary['EndDate']} · Final review unlocked",
        is_dark=ui.is_dark_mode(),
        badge_text="Passed" if passed else "Review",
    )

    if st.button("← Back to My Exams", icon=":material/arrow_back:"):
        st.session_state.pop("review_exam_id", None)
        st.rerun()

    review_note = (
        "Congratulations! You passed this exam. Review each question below."
        if passed
        else "Review your answers and the correct solutions below."
    )
    dynamic.render_score_showcase(
        exam_name=summary["ExamName"],
        grade=grade,
        total_points=total,
        subtitle=review_note,
        is_dark=ui.is_dark_mode(),
        celebrate=should_celebrate,
    )

    # Group choices by QuestionID using full texts returned directly from the database
    grouped: list[dict] = []
    idx_map: dict[int, dict] = {}
    for row in items:
        qid = int(row["QuestionID"])
        if qid not in idx_map:
            is_correct_flag = row.get("IsCorrect")
            if is_correct_flag is None:
                is_correct_flag = (
                    row.get("StudentAnswer") is not None
                    and row.get("StudentAnswer") == row.get("CorrectAnswer")
                )
            entry = {
                "QuestionID": qid,
                "Text": row["QuestionText"],
                "Type": row["Type"],
                "Points": int(row["Points"]),
                "EarnedPoints": int(row["EarnedPoints"]),
                "StudentAnswer": row["StudentAnswer"],
                "StudentAnswerText": row.get("StudentAnswerText"),
                "CorrectAnswer": row["CorrectAnswer"],
                "CorrectAnswerText": row.get("CorrectAnswerText"),
                "IsCorrect": bool(is_correct_flag),
                "Choices": [],
            }
            idx_map[qid] = entry
            grouped.append(entry)
        idx_map[qid]["Choices"].append(
            {
                "Label": row["Label"],
                "Text": row["ChoiceText"],
                "IsCorrect": bool(row["IsCorrectChoice"]),
            }
        )

    for i, q in enumerate(grouped, start=1):
        is_right = q["IsCorrect"]
        result_badge = ui.status_badge("Correct" if is_right else "Wrong")
        with st.container(border=True):
            st.markdown(
                f"{ui.status_badge(q['Type'])} &nbsp; {result_badge} &nbsp; "
                f"**Q{i}** · **Points Earned: {q['EarnedPoints']} / {q['Points']} pts**",
                unsafe_allow_html=True,
            )
            st.markdown(f"#### {q['Text']}")

            for ch in q["Choices"]:
                lbl = ch["Label"]
                is_picked = q["StudentAnswer"] == lbl
                is_correct_ch = ch["IsCorrect"]

                cls = "iti-review-choice"
                tags: list[str] = []
                if is_correct_ch:
                    cls += " iti-review-choice-correct"
                    tags.append("Correct Answer")
                if is_picked:
                    if not is_correct_ch:
                        cls += " iti-review-choice-wrong"
                    tags.append("Your Answer")

                suffix = f" &nbsp; <strong>({', '.join(tags)})</strong>" if tags else ""
                st.markdown(
                    f'<div class="{cls}"><strong>{lbl}.</strong> {ch["Text"]}{suffix}</div>',
                    unsafe_allow_html=True,
                )

            st.write("")
            student_text = q["StudentAnswerText"]
            correct_text = q["CorrectAnswerText"]
            if q["StudentAnswer"] is None:
                student_summary = "No answer submitted (0 pts)"
            elif student_text is not None:
                student_summary = f"{q['StudentAnswer']} — {student_text}"
            else:
                student_summary = f"{q['StudentAnswer']}"

            if q["CorrectAnswer"] is None:
                correct_summary = "Not available"
            elif correct_text is not None:
                correct_summary = f"{q['CorrectAnswer']} — {correct_text}"
            else:
                correct_summary = f"{q['CorrectAnswer']}"

            s_col1, s_col2 = st.columns(2)
            with s_col1:
                st.markdown(f"**Your Answer:** {student_summary}")
            with s_col2:
                st.markdown(f"**Correct Answer:** {correct_summary}")


def _render_take_exam(student_id: int, exam: dict) -> None:
    exam_id = int(exam["ExamID"])

    # Marker disables entry-animation replay inside the exam view
    st.markdown('<span class="iti-exam-mode-marker" style="display:none;"></span>', unsafe_allow_html=True)

    # Anchor timer to SQL Server time; refresh if EndDate changed
    anchor_key = f"exam_time_anchor_{exam_id}"
    existing_anchor = st.session_state.get(anchor_key)
    if existing_anchor is None or existing_anchor[0] != exam["EndDate"]:
        st.session_state[anchor_key] = (exam["EndDate"], exam["ServerTime"], time.monotonic())

    # Sticky live countdown updating every 1 second via st.fragment
    timer_fn = _make_live_timer_fragment(student_id, exam)
    timer_fn()

    st.write("")
    st.markdown(
        f'<div class="iti-eyebrow">Active Exam · {exam["CourseName"]}</div>'
        f'<h1 class="iti-page-title" style="margin-bottom:0.2rem;">{exam["ExamName"]}</h1>',
        unsafe_allow_html=True,
    )
    st.caption(
        f"Total Points: **{exam['TotalPoints']}** · One attempt only · "
        f"Answers save as you move and auto-submit when the scheduled EndDate is reached."
    )

    try:
        rows = db.get_exam_questions_for_student(exam_id)
    except Exception as exc:
        st.error(f"Could not load exam questions: {db.format_db_error(exc)}")
        if st.button("← Back to My Exams"):
            _clear_exam_state(exam_id)
            st.rerun()
        return

    if not rows:
        ui.render_empty_state("No Questions Yet", "This exam has not been populated with questions.")
        if st.button("← Back to My Exams"):
            _clear_exam_state(exam_id)
            st.rerun()
        return

    questions: list[dict] = []
    q_index: dict[int, dict] = {}
    for r in rows:
        qid = int(r["QuestionID"])
        if qid not in q_index:
            item = {
                "QuestionID": qid,
                "Text": r["Text"],
                "Type": r["Type"],
                "Points": int(r["Points"]),
                "Choices": [],
            }
            q_index[qid] = item
            questions.append(item)
        q_index[qid]["Choices"].append((r["Label"], r["ChoiceText"]))

    total_q = len(questions)
    ans_key = f"exam_answers_{exam_id}"
    loaded_key = f"exam_draft_loaded_{exam_id}"
    save_status_key = f"exam_save_status_{exam_id}"
    idx_key = f"exam_q_idx_{exam_id}"
    rev_key = f"exam_review_{exam_id}"

    # Restore any previously saved draft answers from SQL Server once when entering/reloading
    if not st.session_state.get(loaded_key):
        try:
            draft = db.get_student_draft_answers(student_id, exam_id)
        except Exception:
            draft = {}
        existing = st.session_state.get(ans_key, {})
        st.session_state[ans_key] = {**draft, **existing}
        st.session_state[loaded_key] = True

    answers: dict[int, str | None] = st.session_state.setdefault(ans_key, {})
    cur_idx = max(0, min(int(st.session_state.get(idx_key, 0)), total_q - 1))
    st.session_state[idx_key] = cur_idx
    review_mode = bool(st.session_state.get(rev_key, False))
    answered_count = sum(1 for q in questions if answers.get(q["QuestionID"]) is not None)

    c_top1, c_top2, c_top3 = st.columns([2.2, 1, 1], vertical_alignment="center")
    with c_top1:
        st.progress(
            (answered_count / total_q) if total_q > 0 else 0.0,
            text=f"Answered: {answered_count} of {total_q} questions",
        )
    with c_top2:
        st.caption(
            f"Question **{cur_idx + 1}** of **{total_q}**"
            if not review_mode
            else "**Review & Submit**"
        )
    with c_top3:
        if st.button("Exit Exam", icon=":material/arrow_back:", use_container_width=True):
            _clear_exam_state(exam_id)
            st.rerun()

    st.caption("Question navigator:")
    nav_cols = st.columns(min(total_q, 10))
    for i, q in enumerate(questions):
        is_ans = answers.get(q["QuestionID"]) is not None
        label = f"{i + 1} ✓" if is_ans else f"{i + 1}"
        btn_type = "primary" if (not review_mode and i == cur_idx) else "secondary"
        with nav_cols[i % len(nav_cols)]:
            if st.button(label, key=f"jump_{exam_id}_{i}", type=btn_type, use_container_width=True):
                st.session_state[idx_key] = i
                st.session_state[rev_key] = False
                st.rerun()

    st.markdown("---")

    if review_mode:
        unanswered_nums = [
            i + 1 for i, q in enumerate(questions) if answers.get(q["QuestionID"]) is None
        ]
        st.subheader("Confirm Exam Submission")
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Questions", total_q)
        m2.metric("Answered", answered_count)
        m3.metric("Unanswered", len(unanswered_nums))

        if unanswered_nums:
            nums_str = ", ".join(f"Q{n}" for n in unanswered_nums)
            st.warning(f"Unanswered questions: **{nums_str}** (they count as 0 points).")
        else:
            st.success("All questions have been answered.")

        st.dataframe(
            [
                {
                    "Question": f"Q{i + 1}",
                    "Type": q["Type"],
                    "Points": q["Points"],
                    "Your Answer": (
                        f"{answers.get(q['QuestionID'])} — {dict(q['Choices']).get(answers.get(q['QuestionID']), '')}"
                        if answers.get(q["QuestionID"]) is not None
                        else "— Not answered —"
                    ),
                }
                for i, q in enumerate(questions)
            ],
            use_container_width=True,
            hide_index=True,
        )

        confirm = st.checkbox(
            "I confirm I want to submit this exam. Results unlock after the exam EndDate.",
            key=f"confirm_submit_{exam_id}",
        )
        b1, b2 = st.columns(2)
        if b1.button("← Back to Questions", use_container_width=True):
            st.session_state[rev_key] = False
            st.rerun()
        if b2.button(
            "Confirm & Submit Exam",
            type="primary",
            icon=":material/task_alt:",
            use_container_width=True,
        ):
            if not confirm:
                st.warning("Please check the confirmation box before submitting.")
            else:
                try:
                    latest_answers = _collect_latest_answers(exam_id)
                    _perform_submit(student_id, exam, latest_answers, auto=False)
                    ui.flash_success("Exam submitted!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Submission failed: {db.format_db_error(exc)}")
        return

    q = questions[cur_idx]
    qid = q["QuestionID"]
    choice_labels = [lbl for lbl, _ in q["Choices"]]
    choice_map = {lbl: txt for lbl, txt in q["Choices"]}
    saved_ans = answers.get(qid)
    saved_idx = choice_labels.index(saved_ans) if saved_ans in choice_labels else None
    wkey = f"q_radio_{exam_id}_{qid}"

    def _save_choice(target_qid: int = qid, widget_key: str = wkey) -> None:
        val = st.session_state.get(widget_key)
        answers[target_qid] = val
        try:
            db.save_draft_answer(student_id, exam_id, target_qid, val)
            st.session_state[save_status_key] = (
                f"✓ Q{cur_idx + 1} saved to database" if val is not None else f"✓ Q{cur_idx + 1} cleared"
            )
        except Exception as exc:
            st.session_state[save_status_key] = f"⚠ Could not save immediately: {db.format_db_error(exc)}"

    with st.container(border=True):
        st.markdown(
            f"{ui.status_badge(q['Type'])} &nbsp; "
            f"**Question {cur_idx + 1} of {total_q}** · **{q['Points']} pts**",
            unsafe_allow_html=True,
        )
        st.markdown(f"### {q['Text']}")
        picked = st.radio(
            f"Select answer for Question {cur_idx + 1}",
            options=choice_labels,
            index=saved_idx,
            format_func=lambda lbl, cm=choice_map: f"{lbl}. {cm[lbl]}",
            label_visibility="collapsed",
            key=wkey,
            on_change=_save_choice,
        )
        answers[qid] = picked

        save_msg = st.session_state.get(save_status_key)
        if save_msg:
            if save_msg.startswith("⚠"):
                st.warning(save_msg)
            else:
                st.caption(save_msg)

        if saved_ans is not None:
            if st.button("Clear Answer", icon=":material/backspace:", key=f"clear_{exam_id}_{qid}"):
                answers[qid] = None
                st.session_state.pop(wkey, None)
                try:
                    db.save_draft_answer(student_id, exam_id, qid, None)
                    st.session_state[save_status_key] = f"✓ Q{cur_idx + 1} cleared"
                except Exception as exc:
                    st.session_state[save_status_key] = f"⚠ Could not clear immediately: {db.format_db_error(exc)}"
                st.rerun()

    st.write("")
    p_col, mid_col, n_col = st.columns([1, 1, 1])
    with p_col:
        if st.button("← Previous", disabled=(cur_idx == 0), use_container_width=True):
            st.session_state[idx_key] = cur_idx - 1
            st.rerun()
    with mid_col:
        if st.button("Review & Submit", icon=":material/fact_check:", use_container_width=True):
            st.session_state[rev_key] = True
            st.rerun()
    with n_col:
        if cur_idx < total_q - 1:
            if st.button("Next →", type="primary", use_container_width=True):
                st.session_state[idx_key] = cur_idx + 1
                st.rerun()
        else:
            if st.button("Finish & Review →", type="primary", use_container_width=True):
                st.session_state[rev_key] = True
                st.rerun()


def render() -> None:
    user = st.session_state["user"]
    student_id = int(user["id"])

    # Record any missed ended exams safely (never touches existing submissions)
    try:
        db.record_missed_exams(student_id=student_id)
    except Exception:
        pass

    review_exam_id = st.session_state.get("review_exam_id")
    if review_exam_id is not None:
        _render_review(student_id, int(review_exam_id))
        return

    try:
        exams = db.get_student_exams(student_id)
    except Exception as exc:
        ui.render_page_header(eyebrow="Student Portal", title="My Exams")
        st.error(f"Could not load exams: {db.format_db_error(exc)}")
        return

    active_exam_id = st.session_state.get("active_exam_id")
    if active_exam_id is not None:
        match = next((e for e in exams if int(e["ExamID"]) == int(active_exam_id)), None)
        if (
            match
            and match["ExamStatus"] == "Open"
            and not match.get("HasSubmitted", False)
            and int(match["QuestionCount"]) > 0
        ):
            _render_take_exam(student_id, match)
            return
        _clear_exam_state(int(active_exam_id))

    ui.show_flashes()
    is_dark = ui.is_dark_mode()
    dynamic.render_animated_banner(
        eyebrow="Student Portal",
        title="My Exams",
        subtitle=f"Welcome, {user['fname']} {user['lname']} · {user['branch_name']} / {user['track_name']}",
        is_dark=is_dark,
        badge_text="Student Hub",
    )

    last_result = st.session_state.get("last_exam_result")
    if last_result is not None:
        _render_submission_notice(last_result)

    if not exams:
        ui.render_empty_state(
            "No Exams Assigned Yet",
            "Ask your instructor to enroll you in a course to see your scheduled exams.",
        )
        return

    st.caption(f"Database server time (UTC on Azure SQL): `{exams[0]['ServerTime']}`")

    open_cnt = sum(1 for e in exams if e["ExamStatus"] == "Open")
    upcoming_cnt = sum(1 for e in exams if e["ExamStatus"] == "Upcoming")
    revealed_graded = [
        e for e in exams if e["IsAfterEnd"] and e["Grade"] is not None and int(e["TotalPoints"]) > 0
    ]
    avg_pct = (
        sum(float(e["Grade"]) / int(e["TotalPoints"]) * 100 for e in revealed_graded)
        / len(revealed_graded)
        if revealed_graded
        else None
    )

    completed_cnt = sum(1 for e in exams if e["ExamStatus"] in ("Submitted", "Missed"))
    dynamic.render_kpi_cards(
        [
            {"label": "Total Exams", "value": len(exams), "sub": "Enrolled courses"},
            {"label": "Open Now", "value": open_cnt, "sub": "Ready to take" if open_cnt else "None active"},
            {"label": "Upcoming", "value": upcoming_cnt, "sub": "Scheduled soon"},
            {
                "label": "Completed",
                "value": completed_cnt,
                "sub": f"Avg: {avg_pct:.1f}%" if avg_pct is not None else "Results after EndDate",
                "pct": round(avg_pct, 1) if avg_pct is not None else None,
            },
        ],
        is_dark=is_dark,
    )

    st.write("")
    f_col1, f_col2 = st.columns([2, 1])
    search_q = f_col1.text_input(
        "Search exams or courses",
        placeholder="Type exam or course name...",
        icon=":material/search:",
    )
    status_filter = f_col2.selectbox(
        "Status",
        ["All", "Open", "Upcoming", "Submitted", "Missed", "Expired"],
    )

    filtered = ui.filter_rows(exams, search_q, ["ExamName", "CourseName"])
    if status_filter != "All":
        filtered = [e for e in filtered if e["ExamStatus"] == status_filter]

    if not filtered:
        ui.render_empty_state(
            "No Matching Exams",
            "Try clearing your search or selecting a different status filter.",
        )
        return

    cols = st.columns(2, gap="medium")
    for i, exam in enumerate(filtered):
        total = int(exam["TotalPoints"])
        qcount = int(exam["QuestionCount"])
        status = exam["ExamStatus"]
        is_after_end = bool(exam["IsAfterEnd"])
        has_submitted = bool(exam["HasSubmitted"])
        has_attempt = bool(exam.get("HasAttempt", has_submitted))
        grade = exam["Grade"]

        with cols[i % 2]:
            with st.container(border=True):
                st.markdown(ui.status_badge(status), unsafe_allow_html=True)
                st.markdown(
                    f'<div class="iti-card-title">{exam["ExamName"]}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'<div class="iti-meta"><strong>Course:</strong> {exam["CourseName"]}</div>'
                    f'<div class="iti-meta"><strong>Questions:</strong> {qcount} &nbsp;·&nbsp; '
                    f'<strong>Points:</strong> {total}</div>'
                    f'<div class="iti-meta"><strong>Window:</strong> {exam["StartDate"]} → {exam["EndDate"]}</div>',
                    unsafe_allow_html=True,
                )
                st.write("")

                if status in ("Submitted", "Missed"):
                    if not is_after_end:
                        # Hide grade, score, progress bar, and review before EndDate
                        st.info(f"Submitted. Results unlock after {exam['EndDate']}.")
                    elif grade is not None:
                        g_val = float(grade)
                        ratio = min(max(g_val / total, 0.0), 1.0) if total > 0 else 0.0
                        pct = ratio * 100.0
                        st.markdown(f"**Grade:** {g_val:.2f} / {total} ({pct:.1f}%)")
                        st.progress(ratio)
                        if has_attempt and st.button(
                            "View Answer Review",
                            key=f"rev_{exam['ExamID']}",
                            icon=":material/fact_check:",
                            use_container_width=True,
                        ):
                            st.session_state["review_exam_id"] = int(exam["ExamID"])
                            st.rerun()
                elif status == "Open":
                    if qcount > 0:
                        btn_label = "Resume Exam" if (has_attempt and not has_submitted) else "Take Exam"
                        if st.button(
                            btn_label,
                            key=f"take_{exam['ExamID']}",
                            type="primary",
                            icon=":material/play_arrow:",
                            use_container_width=True,
                        ):
                            st.session_state.pop("last_exam_result", None)
                            st.session_state["active_exam_id"] = int(exam["ExamID"])
                            st.rerun()
                    else:
                        st.info("Waiting for instructor to generate questions.")
                elif status == "Upcoming":
                    st.caption("Available when the exam window opens.")
                else:
                    st.caption("This exam window has expired without questions or a submission.")
