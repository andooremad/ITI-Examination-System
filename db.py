"""All database access for the ITI Examination System.

Rules:
- One function per operation; Streamlit views never contain SQL.
- Calls existing stored procedures from script.sql where available, and missing
  procedures from procedures.sql.
- Parameterized queries only; never execute DDL (CREATE/ALTER/DROP).
- Enforces hiding student grades, scores, and answers before EndDate using SQL Server time.
"""

from __future__ import annotations

import json
import os
import re
from contextlib import contextmanager
from datetime import date, datetime
from typing import Any

import pyodbc
from dotenv import load_dotenv

load_dotenv()


class DatabaseConfigError(RuntimeError):
    """Raised when database configuration is missing from .env."""


def get_connection_string() -> str:
    """Read the ODBC connection string from the DB_CONNECTION_STRING env var."""
    conn_str = os.getenv("DB_CONNECTION_STRING", "").strip()
    if not conn_str:
        raise DatabaseConfigError(
            "DB_CONNECTION_STRING is missing. Copy .env.example to .env and set your Azure SQL connection string."
        )
    return conn_str


def get_connection() -> pyodbc.Connection:
    """Open a new pyodbc connection with autocommit disabled."""
    return pyodbc.connect(get_connection_string(), autocommit=False, timeout=15)


@contextmanager
def db_cursor():
    """Yield a cursor inside a transaction; commit on success, rollback on error."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def _rows_to_dicts(cursor: pyodbc.Cursor) -> list[dict[str, Any]]:
    """Convert all rows from a cursor's current result set into a list of dicts."""
    if cursor.description is None:
        return []
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _row_to_dict(cursor: pyodbc.Cursor) -> dict[str, Any] | None:
    """Convert the first row from a cursor's current result set into a dict."""
    if cursor.description is None:
        return None
    row = cursor.fetchone()
    if row is None:
        return None
    columns = [col[0] for col in cursor.description]
    return dict(zip(columns, row))


def _first_result_set_row(cursor: pyodbc.Cursor) -> dict[str, Any] | None:
    """Advance past non-row-returning statements and return the first row dict."""
    while True:
        if cursor.description is not None:
            return _row_to_dict(cursor)
        if not cursor.nextset():
            return None


def format_db_error(exc: Exception) -> str:
    """Turn a pyodbc or validation error into a clean message for the UI."""
    if isinstance(exc, (ValueError, DatabaseConfigError)):
        return str(exc)
    if isinstance(exc, pyodbc.Error):
        raw = str(exc.args[1]) if len(exc.args) > 1 else str(exc)
        cleaned = re.sub(r"(\[[^\]]*\])+", "", raw).strip()
        cleaned = re.sub(r"\(\d+\)\s*\(SQLExecDirectW\);?.*$", "", cleaned).strip()
        return cleaned or raw
    return str(exc)


# ==============================================================================
# UTILITY
# ==============================================================================

def get_server_time() -> datetime:
    """Return SQL Server's current datetime2(0) via SP_GetServerTime."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetServerTime}")
        row = cur.fetchone()
        return row[0]


def test_connection() -> datetime:
    """Verify database connectivity and return the SQL Server current datetime."""
    return get_server_time()


# ==============================================================================
# AUTH, USERS & PASSWORD MANAGEMENT
# ==============================================================================

def get_student_by_email(email: str) -> dict[str, Any] | None:
    """Fetch a student account record by email for login via SP_GetStudentByEmail."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetStudentByEmail (?)}", (email,))
        return _row_to_dict(cur)


def get_instructor_by_email(email: str) -> dict[str, Any] | None:
    """Fetch an instructor account record by email for login via SP_GetInstructorByEmail."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetInstructorByEmail (?)}", (email,))
        return _row_to_dict(cur)


def add_student(
    fname: str,
    lname: str,
    email: str,
    date_of_birth: date,
    password_hash: str,
    branch_id: int,
    track_id: int,
    status: str = "Active",
) -> None:
    """Add a student using existing usp_AddStudent."""
    with db_cursor() as cur:
        cur.execute(
            "{CALL usp_AddStudent (?, ?, ?, ?, ?, ?, ?, ?)}",
            (fname, lname, email, date_of_birth, status, password_hash, int(branch_id), int(track_id)),
        )


def add_instructor(
    fname: str,
    lname: str,
    email: str,
    password_hash: str,
    branch_id: int,
    track_id: int,
    phone: str | None = None,
) -> int:
    """Add an instructor using existing usp_Instructor_Register and return InstructorID."""
    clean_phone = phone.strip() if phone and phone.strip() else None
    with db_cursor() as cur:
        cur.execute(
            "{CALL usp_Instructor_Register (?, ?, ?, ?, ?, ?, ?)}",
            (fname, lname, email, password_hash, int(branch_id), int(track_id), clean_phone),
        )
        row = _first_result_set_row(cur)
        return int(list(row.values())[0]) if row else 0


def change_student_password(student_id: int, old_hash: str, new_hash: str) -> None:
    """Change a student's password using existing usp_update_password."""
    with db_cursor() as cur:
        cur.execute(
            "{CALL usp_update_password (?, ?, ?)}",
            (int(student_id), old_hash, new_hash),
        )


def change_instructor_password(instructor_id: int, old_hash: str, new_hash: str) -> None:
    """Change an instructor's password via SP_UpdateInstructorPassword."""
    with db_cursor() as cur:
        cur.execute(
            "{CALL SP_UpdateInstructorPassword (?, ?, ?)}",
            (int(instructor_id), old_hash, new_hash),
        )


def reset_student_password(student_id: int, new_hash: str) -> None:
    """Reset a student's password (instructor/CLI) via SP_ResetStudentPassword."""
    with db_cursor() as cur:
        cur.execute(
            "{CALL SP_ResetStudentPassword (?, ?)}",
            (int(student_id), new_hash),
        )


def reset_instructor_password(instructor_id: int, new_hash: str) -> None:
    """Reset an instructor's password (instructor/CLI) via SP_ResetInstructorPassword."""
    with db_cursor() as cur:
        cur.execute(
            "{CALL SP_ResetInstructorPassword (?, ?)}",
            (int(instructor_id), new_hash),
        )


def get_accounts_for_password_init() -> list[dict[str, Any]]:
    """Return all Student and Instructor accounts with PasswordHash for set_passwords.py."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetAccountsForPasswordInit}")
        return _rows_to_dicts(cur)


# ==============================================================================
# BRANCHES (existing usp_Branch_*)
# ==============================================================================

def get_all_branches() -> list[dict[str, Any]]:
    """Return all branches using existing usp_Branch_Get."""
    with db_cursor() as cur:
        cur.execute("{CALL usp_Branch_Get (?)}", (None,))
        return sorted(_rows_to_dicts(cur), key=lambda r: r["BranchName"].lower())


def insert_branch(branch_name: str, location: str) -> int:
    """Create a branch using existing usp_Branch_Add and return BranchID."""
    with db_cursor() as cur:
        cur.execute("{CALL usp_Branch_Add (?, ?)}", (branch_name, location))
        row = _first_result_set_row(cur)
        return int(list(row.values())[0]) if row else 0


def update_branch(branch_id: int, branch_name: str, location: str) -> None:
    """Update a branch using existing usp_Branch_Update."""
    with db_cursor() as cur:
        cur.execute("{CALL usp_Branch_Update (?, ?, ?)}", (int(branch_id), branch_name, location))


def delete_branch(branch_id: int) -> None:
    """Delete a branch using existing usp_Branch_Delete."""
    with db_cursor() as cur:
        cur.execute("{CALL usp_Branch_Delete (?)}", (int(branch_id),))


# ==============================================================================
# TRACKS (existing usp_Track_*)
# ==============================================================================

def get_all_tracks() -> list[dict[str, Any]]:
    """Return all tracks using existing usp_Track_Get."""
    with db_cursor() as cur:
        cur.execute("{CALL usp_Track_Get (?)}", (None,))
        return sorted(_rows_to_dicts(cur), key=lambda r: r["TrackName"].lower())


def insert_track(track_name: str, track_description: str | None) -> int:
    """Create a track using existing usp_Track_Add and return TrackID."""
    desc = track_description.strip() if track_description and track_description.strip() else None
    with db_cursor() as cur:
        cur.execute("{CALL usp_Track_Add (?, ?)}", (track_name, desc))
        row = _first_result_set_row(cur)
        return int(list(row.values())[0]) if row else 0


def update_track(track_id: int, track_name: str, track_description: str | None) -> None:
    """Update a track using existing usp_Track_Update."""
    desc = track_description.strip() if track_description and track_description.strip() else None
    with db_cursor() as cur:
        cur.execute("{CALL usp_Track_Update (?, ?, ?)}", (int(track_id), track_name, desc))


def delete_track(track_id: int) -> None:
    """Delete a track using existing usp_Track_Delete."""
    with db_cursor() as cur:
        cur.execute("{CALL usp_Track_Delete (?)}", (int(track_id),))


# ==============================================================================
# BRANCH - TRACK LINKS (existing usp_Contain_*)
# ==============================================================================

def get_all_branch_tracks() -> list[dict[str, Any]]:
    """Return all branch-track links using existing usp_Contain_Get."""
    with db_cursor() as cur:
        cur.execute("{CALL usp_Contain_Get (?, ?)}", (None, None))
        return sorted(
            _rows_to_dicts(cur),
            key=lambda r: (r["BranchName"].lower(), r["TrackName"].lower()),
        )


def link_branch_track(branch_id: int, track_id: int) -> None:
    """Link a track to a branch using existing usp_Contain_Add."""
    with db_cursor() as cur:
        cur.execute("{CALL usp_Contain_Add (?, ?)}", (int(branch_id), int(track_id)))


def unlink_branch_track(branch_id: int, track_id: int) -> None:
    """Remove a branch-track link using existing usp_Contain_Delete."""
    with db_cursor() as cur:
        cur.execute("{CALL usp_Contain_Delete (?, ?)}", (int(branch_id), int(track_id)))


# ==============================================================================
# COURSES (existing AddCourse / GetCourses / UpdateCourse / DeleteCourse)
# ==============================================================================

def get_all_courses() -> list[dict[str, Any]]:
    """Return all courses using existing GetCourses."""
    with db_cursor() as cur:
        cur.execute("{CALL GetCourses}")
        return sorted(_rows_to_dicts(cur), key=lambda r: r["CourseName"].lower())


def insert_course(course_name: str, course_description: str | None) -> int:
    """Create a course using existing AddCourse (raises if duplicate)."""
    desc = course_description.strip() if course_description and course_description.strip() else None
    with db_cursor() as cur:
        cur.execute("{CALL AddCourse (?, ?)}", (course_name, desc))
        row = _first_result_set_row(cur)
        if row is None:
            raise ValueError("Course already exists.")
        return int(list(row.values())[0])


def update_course(course_id: int, course_name: str, course_description: str | None) -> None:
    """Update a course using existing UpdateCourse."""
    desc = course_description.strip() if course_description and course_description.strip() else None
    with db_cursor() as cur:
        cur.execute("{CALL UpdateCourse (?, ?, ?)}", (int(course_id), course_name, desc))


def delete_course(course_id: int) -> None:
    """Delete a course using existing DeleteCourse (raises if still referenced)."""
    with db_cursor() as cur:
        cur.execute("{CALL DeleteCourse (?)}", (int(course_id),))
        cur.execute("{CALL GetCourses}")
        still_exists = any(int(r["CourseID"]) == int(course_id) for r in _rows_to_dicts(cur))
        if still_exists:
            raise ValueError(
                "Cannot delete this course because it has enrolled students, questions, or exams."
            )


# ==============================================================================
# TRACK - COURSE LINKS (existing Assign/Remove + SP_GetAllTrackCourses)
# ==============================================================================

def get_all_track_courses() -> list[dict[str, Any]]:
    """Return all track-course links via SP_GetAllTrackCourses."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetAllTrackCourses}")
        return _rows_to_dicts(cur)


def link_track_course(track_id: int, course_id: int) -> None:
    """Link a course to a track using existing AssignCourseToTrack."""
    with db_cursor() as cur:
        cur.execute("{CALL GetTrackCourses (?)}", (int(track_id),))
        if any(int(r["CourseID"]) == int(course_id) for r in _rows_to_dicts(cur)):
            raise ValueError("Course is already linked to this track.")
        cur.execute("{CALL AssignCourseToTrack (?, ?)}", (int(track_id), int(course_id)))


def unlink_track_course(track_id: int, course_id: int) -> None:
    """Remove a track-course link using existing RemoveCourseFromTrack."""
    with db_cursor() as cur:
        cur.execute("{CALL RemoveCourseFromTrack (?, ?)}", (int(track_id), int(course_id)))


# ==============================================================================
# TOPICS (existing AddTopic / GetTopics / UpdateTopic / DeleteTopic)
# ==============================================================================

def get_topics_by_course(course_id: int) -> list[dict[str, Any]]:
    """Return all topics for a course using existing SP_Report_CourseTopics."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_Report_CourseTopics (?)}", (int(course_id),))
        rows = _rows_to_dicts(cur)
        for r in rows:
            r["CourseID"] = int(course_id)
        return rows


def insert_topic(course_id: int, topic_number: int, topic_name: str) -> None:
    """Insert a topic using existing AddTopic (raises if duplicate number)."""
    with db_cursor() as cur:
        cur.execute("{CALL GetTopics (?)}", (int(course_id),))
        if any(int(r["TopicNumber"]) == int(topic_number) for r in _rows_to_dicts(cur)):
            raise ValueError(f"Topic number {topic_number} already exists for this course.")
        cur.execute("{CALL AddTopic (?, ?, ?)}", (int(course_id), int(topic_number), topic_name))


def update_topic(course_id: int, topic_number: int, topic_name: str) -> None:
    """Update a topic using existing UpdateTopic."""
    with db_cursor() as cur:
        cur.execute("{CALL UpdateTopic (?, ?, ?)}", (int(course_id), int(topic_number), topic_name))


def delete_topic(course_id: int, topic_number: int) -> None:
    """Delete a topic using existing DeleteTopic."""
    with db_cursor() as cur:
        cur.execute("{CALL DeleteTopic (?, ?)}", (int(course_id), int(topic_number)))


# ==============================================================================
# QUESTIONS & CHOICES (existing SP_*Question, SP_UpdateChoice + procedures.sql)
# ==============================================================================

def _validate_choices(qtype: str, choices: list[dict[str, Any]]) -> None:
    """Validate MCQ (A-D) or TF (A-B) choices with exactly one correct answer."""
    expected_labels = ["A", "B", "C", "D"] if qtype == "MCQ" else ["A", "B"] if qtype == "TF" else None
    if expected_labels is None:
        raise ValueError("Question Type must be 'MCQ' or 'TF'.")

    labels = [c["Label"] for c in choices]
    if sorted(labels) != expected_labels:
        raise ValueError(f"{qtype} questions must have exact choice labels: {', '.join(expected_labels)}.")

    for c in choices:
        if not str(c["Text"]).strip():
            raise ValueError(f"Choice {c['Label']} text cannot be empty.")

    correct_count = sum(1 for c in choices if bool(c["IsCorrect"]))
    if correct_count != 1:
        raise ValueError("Exactly one choice must be marked as correct.")


def get_all_questions() -> list[dict[str, Any]]:
    """Return all questions using existing SP_GetAllQuestions."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetAllQuestions}")
        return _rows_to_dicts(cur)


def get_question_by_id(question_id: int) -> dict[str, Any] | None:
    """Return a single question (with its choices) using existing SP_GetQuestionByID."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetQuestionByID (?)}", (int(question_id),))
        q = _row_to_dict(cur)
        if q is None:
            return None
        if cur.nextset():
            q["Choices"] = _rows_to_dicts(cur)
        return q


def get_questions_by_course(course_id: int) -> list[dict[str, Any]]:
    """Return all questions for a course via SP_GetQuestionsByCourse."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetQuestionsByCourse (?)}", (int(course_id),))
        return _rows_to_dicts(cur)


def get_choices_by_question(question_id: int) -> list[dict[str, Any]]:
    """Return all choices (including IsCorrect) via SP_GetChoicesByQuestion (instructor only)."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetChoicesByQuestion (?)}", (int(question_id),))
        return _rows_to_dicts(cur)


def create_question_with_choices(
    text: str,
    qtype: str,
    points: int,
    course_id: int,
    choices: list[dict[str, Any]],
) -> int:
    """Insert a question and its choices atomically via existing SP_InsertQuestion."""
    clean_text = text.strip()
    if not clean_text:
        raise ValueError("Question text cannot be empty.")
    if len(clean_text) > 200:
        raise ValueError("SP_InsertQuestion limits question text to 200 characters.")
    if points <= 0:
        raise ValueError("Points must be greater than 0.")
    _validate_choices(qtype, choices)

    # Pass dbo.QuestionChoices TVP via a parameterized table variable batch
    placeholders = ", ".join("(?, ?, ?)" for _ in choices)
    params: list[Any] = []
    for c in choices:
        params.extend([c["Label"], c["Text"].strip(), bool(c["IsCorrect"])])
    params.extend([clean_text, qtype, int(points), int(course_id)])

    sql = f"""
        SET NOCOUNT ON;
        DECLARE @c dbo.QuestionChoices;
        INSERT INTO @c (Label, [Text], IsCorrect) VALUES {placeholders};
        EXEC dbo.SP_InsertQuestion
            @text = ?,
            @type = ?,
            @points = ?,
            @cid = ?,
            @choices = @c;
    """
    with db_cursor() as cur:
        cur.execute(sql, params)
        row = _first_result_set_row(cur)
        return int(list(row.values())[0]) if row else 0


def update_question_with_choices(
    question_id: int,
    text: str,
    qtype: str,
    points: int,
    course_id: int,
    choices: list[dict[str, Any]],
) -> None:
    """Update a question and all its choices using existing SP_UpdateQuestion & SP_UpdateChoice.

    Note: SP_UpdateQuestion now takes 4 args (@qid, @text, @points, @cid).
    The new correct choice is updated FIRST so SP_UpdateChoice flips the previous
    correct choice to 0 automatically instead of throwing error 50030.
    """
    clean_text = text.strip()
    if not clean_text:
        raise ValueError("Question text cannot be empty.")
    if len(clean_text) > 200:
        raise ValueError("SP_UpdateQuestion limits question text to 200 characters.")
    if points <= 0:
        raise ValueError("Points must be greater than 0.")
    _validate_choices(qtype, choices)

    ordered_choices = sorted(choices, key=lambda c: (0 if bool(c["IsCorrect"]) else 1, c["Label"]))

    with db_cursor() as cur:
        cur.execute(
            "{CALL SP_UpdateQuestion (?, ?, ?, ?)}",
            (int(question_id), clean_text, int(points), int(course_id)),
        )
        for c in ordered_choices:
            cur.execute(
                "{CALL SP_UpdateChoice (?, ?, ?, ?)}",
                (int(question_id), c["Label"], c["Text"].strip(), bool(c["IsCorrect"])),
            )


def delete_question(question_id: int) -> None:
    """Delete a question using existing SP_DeleteQuestion."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_DeleteQuestion (?)}", (int(question_id),))


# ==============================================================================
# STUDENTS & COURSE ENROLLMENTS
# ==============================================================================

def get_all_students() -> list[dict[str, Any]]:
    """Return all students (without PasswordHash) using existing usp_get_student."""
    with db_cursor() as cur:
        cur.execute("{CALL usp_get_student (?, ?)}", (None, None))
        return sorted(
            _rows_to_dicts(cur),
            key=lambda r: (r["FName"].lower(), r["LName"].lower()),
        )


def get_student_enrollments() -> list[dict[str, Any]]:
    """Return all Student_Course enrollments via SP_GetStudentEnrollments."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetStudentEnrollments}")
        return _rows_to_dicts(cur)


def enroll_student_in_course(student_id: int, course_id: int) -> None:
    """Enroll a student in a course via SP_EnrollStudent."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_EnrollStudent (?, ?)}", (int(student_id), int(course_id)))


def unenroll_student_from_course(student_id: int, course_id: int) -> None:
    """Unenroll a student using existing usp_drop_student_course."""
    with db_cursor() as cur:
        cur.execute("{CALL usp_drop_student_course (?, ?)}", (int(student_id), int(course_id)))


# ==============================================================================
# INSTRUCTORS & COURSE ASSIGNMENTS
# ==============================================================================

def get_all_instructors() -> list[dict[str, Any]]:
    """Return all instructors (without PasswordHash) via SP_GetAllInstructors."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetAllInstructors}")
        return _rows_to_dicts(cur)


def get_instructor_courses() -> list[dict[str, Any]]:
    """Return all instructor_course assignments via SP_GetInstructorCoursesAll."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetInstructorCoursesAll}")
        return _rows_to_dicts(cur)


def assign_instructor_to_course(instructor_id: int, course_id: int) -> None:
    """Assign an instructor to a course using existing AssignInstructorToCourse."""
    with db_cursor() as cur:
        cur.execute("{CALL GetInstructorCourses (?)}", (int(instructor_id),))
        if any(int(r["CourseID"]) == int(course_id) for r in _rows_to_dicts(cur)):
            raise ValueError("Instructor is already assigned to this course.")
        cur.execute("{CALL AssignInstructorToCourse (?, ?)}", (int(instructor_id), int(course_id)))


def unassign_instructor_from_course(instructor_id: int, course_id: int) -> None:
    """Unassign an instructor using existing RemoveInstructorFromCourse."""
    with db_cursor() as cur:
        cur.execute(
            "{CALL RemoveInstructorFromCourse (?, ?)}",
            (int(instructor_id), int(course_id)),
        )


# ==============================================================================
# EXAMS, GENERATION, MISSED EXAMS & GRADES (INSTRUCTOR)
# ==============================================================================

def get_all_exams() -> list[dict[str, Any]]:
    """Return all exams via SP_GetAllExams."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetAllExams}")
        return _rows_to_dicts(cur)


def create_exam(
    exam_name: str,
    course_id: int,
    start_date: datetime,
    end_date: datetime,
) -> int:
    """Create a new exam via SP_CreateExam and return ExamID."""
    if not exam_name.strip():
        raise ValueError("Exam name cannot be empty.")
    start_dt = start_date.replace(microsecond=0)
    end_dt = end_date.replace(microsecond=0)
    if end_dt <= start_dt:
        raise ValueError("EndDate must be after StartDate.")

    with db_cursor() as cur:
        cur.execute(
            "{CALL SP_CreateExam (?, ?, ?, ?)}",
            (exam_name.strip(), int(course_id), start_dt, end_dt),
        )
        row = _first_result_set_row(cur)
        return int(list(row.values())[0]) if row else 0


def delete_exam(exam_id: int) -> None:
    """Delete an exam via SP_DeleteExam (blocks if students attempted it)."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_DeleteExam (?)}", (int(exam_id),))


def get_course_question_counts(course_id: int) -> dict[str, int]:
    """Return valid MCQ and TF question counts matching GenerateExam rules."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetCourseQuestionCounts (?)}", (int(course_id),))
        row = cur.fetchone()
        return {
            "MCQCount": int(row[0] or 0) if row else 0,
            "TFCount": int(row[1] or 0) if row else 0,
        }


def get_exam_questions_for_instructor(exam_id: int) -> list[dict[str, Any]]:
    """Return questions and choices (including IsCorrect) via SP_GetExamQuestionsForInstructor."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetExamQuestionsForInstructor (?)}", (int(exam_id),))
        return _rows_to_dicts(cur)


def generate_exam_questions(exam_id: int, num_mcq: int, num_tf: int) -> dict[str, int]:
    """Generate random exam questions using existing GenerateExam."""
    with db_cursor() as cur:
        cur.execute(
            "{CALL GenerateExam (?, ?, ?)}",
            (int(exam_id), int(num_mcq), int(num_tf)),
        )
        cur.execute("{CALL SP_GetAllExams}")
        exam = next((e for e in _rows_to_dicts(cur) if int(e["ExamID"]) == int(exam_id)), None)
        return {
            "QuestionCount": int(exam["QuestionCount"]) if exam else (int(num_mcq) + int(num_tf)),
            "TotalPoints": int(exam["TotalPoints"]) if exam else 0,
        }


def record_missed_exams(exam_id: int | None = None, student_id: int | None = None) -> int:
    """Record grade 0 and empty answers for missed ended exams via SP_RecordMissedExams.

    Never touches existing student_exam or Answer rows.
    """
    with db_cursor() as cur:
        cur.execute(
            "{CALL SP_RecordMissedExams (?, ?)}",
            (
                int(exam_id) if exam_id is not None else None,
                int(student_id) if student_id is not None else None,
            ),
        )
        row = _first_result_set_row(cur)
        return int(list(row.values())[0]) if row else 0


def get_exam_grades(exam_id: int) -> list[dict[str, Any]]:
    """Return exam grades and status (Submitted/Missed/Pending) via SP_GetExamGrades."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetExamGrades (?)}", (int(exam_id),))
        return _rows_to_dicts(cur)


def get_student_exam_answers(student_id: int, exam_id: int) -> list[dict[str, Any]]:
    """Return a student's answers vs correct answers using existing SP_Report_StudentExamAnswers."""
    with db_cursor() as cur:
        cur.execute(
            "{CALL SP_Report_StudentExamAnswers (?, ?)}",
            (int(exam_id), int(student_id)),
        )
        rows = _rows_to_dicts(cur)
        for r in rows:
            r["Text"] = r.get("Question")
            r["CorrectLabel"] = r.get("CorrectAnswer")
            r["CorrectText"] = r.get("CorrectAnswerText")
            r["IsCorrect"] = (
                1 if r.get("StudentAnswer") and r.get("StudentAnswer") == r.get("CorrectAnswer") else 0
            )
        return rows


# ==============================================================================
# STUDENT EXAMS, SUBMISSION, CORRECTION & REVIEW (HIDDEN BEFORE EndDate)
# ==============================================================================

def get_student_exams(student_id: int) -> list[dict[str, Any]]:
    """Return exams for a student via SP_GetStudentExams.

    Server time enforces hiding Grade until after EndDate.
    """
    with db_cursor() as cur:
        cur.execute("{CALL SP_GetStudentExams (?)}", (int(student_id),))
        rows = _rows_to_dicts(cur)
        # Defense-in-depth: also strip Grade in Python if SQL Server time <= EndDate
        for r in rows:
            server_time = r.get("ServerTime")
            end_date = r.get("EndDate")
            if server_time is not None and end_date is not None and server_time <= end_date:
                r["Grade"] = None
                r["IsAfterEnd"] = False
            else:
                r["IsAfterEnd"] = bool(r.get("IsAfterEnd"))
            r["HasSubmitted"] = bool(r.get("HasSubmitted"))
            r["HasAttempt"] = bool(r.get("HasAttempt", r.get("HasSubmitted")))
        return rows


def get_exam_questions_for_student(exam_id: int) -> list[dict[str, Any]]:
    """Return exam questions and choices WITHOUT IsCorrect via existing SP_Report_ExamQuestions."""
    with db_cursor() as cur:
        cur.execute("{CALL SP_Report_ExamQuestions (?)}", (int(exam_id),))
        rows = _rows_to_dicts(cur)
        for r in rows:
            r["Text"] = r.get("Question")
            r["ChoiceText"] = r.get("Choice")
        return rows


def save_draft_answer(
    student_id: int,
    exam_id: int,
    question_id: int,
    student_answer: str | None,
) -> dict[str, Any] | None:
    """Persist a single selected/cleared answer immediately via SP_SaveDraftAnswer."""
    clean_ans = str(student_answer).strip().upper() if student_answer else None
    with db_cursor() as cur:
        cur.execute(
            "{CALL SP_SaveDraftAnswer (?, ?, ?, ?)}",
            (int(student_id), int(exam_id), int(question_id), clean_ans),
        )
        return _first_result_set_row(cur)


def get_student_draft_answers(student_id: int, exam_id: int) -> dict[int, str | None]:
    """Load saved draft answers for an open exam via SP_GetStudentDraftAnswers."""
    with db_cursor() as cur:
        cur.execute(
            "{CALL SP_GetStudentDraftAnswers (?, ?)}",
            (int(student_id), int(exam_id)),
        )
        rows = _rows_to_dicts(cur)
        return {int(r["QuestionID"]): r["StudentAnswer"] for r in rows}


def submit_and_correct_exam(
    student_id: int,
    exam_id: int,
    answers: dict[int, str | None],
    is_auto_submit: bool = False,
) -> dict[str, Any]:
    """Finalize and grade an exam idempotently via SP_FinalizeExamSubmission (calls CorrectExam).

    - Merges any provided answers with answers already saved via SP_SaveDraftAnswer.
    - Unanswered questions are stored as NULL and receive 0 points.
    - Enforces hiding Grade / TotalPoints before EndDate using SQL Server time.
    """
    payload = [
        {"QuestionID": int(qid), "StudentAnswer": (str(ans).strip().upper() if ans else None)}
        for qid, ans in answers.items()
    ]
    answers_json = json.dumps(payload)

    with db_cursor() as cur:
        cur.execute(
            "{CALL SP_FinalizeExamSubmission (?, ?, ?, ?)}",
            (int(student_id), int(exam_id), answers_json, bool(is_auto_submit)),
        )
        row = _first_result_set_row(cur)
        if row is None:
            raise ValueError("Exam submission returned no result.")

        results_visible = bool(row.get("ResultsVisible"))
        return {
            "Submitted": True,
            "AlreadySubmitted": bool(row.get("AlreadySubmitted")),
            "ResultsVisible": results_visible,
            "EndDate": row.get("EndDate"),
            "Grade": float(row["Grade"]) if (results_visible and row.get("Grade") is not None) else None,
            "TotalPoints": int(row["TotalPoints"]) if (results_visible and row.get("TotalPoints") is not None) else None,
        }


def get_student_exam_review(exam_id: int, student_id: int) -> dict[str, Any]:
    """Return full exam review (summary + all questions/choices) via SP_GetStudentExamReview.

    SQL Server strictly enforces SYSDATETIME() > EndDate and throws 52040 if too early.
    """
    with db_cursor() as cur:
        cur.execute(
            "{CALL SP_GetStudentExamReview (?, ?)}",
            (int(exam_id), int(student_id)),
        )
        summary = _row_to_dict(cur)
        items: list[dict[str, Any]] = []
        if cur.nextset():
            items = _rows_to_dicts(cur)

        if summary is None:
            raise ValueError("Review is not available for this exam.")

        # Defense-in-depth check against SQL Server time returned in summary
        if summary["ServerTime"] <= summary["EndDate"]:
            raise ValueError("Results and answer review are locked until the exam ends.")

        return {
            "Summary": summary,
            "Items": items,
        }
