# Stored Procedures Reference

All database calls live in [db.py](db.py). Every operation now calls a stored procedure — either an **existing procedure** from `script.sql` or a **new procedure** defined in [procedures.sql](procedures.sql).

---

## Existing Procedures Used from `script.sql`

| Area | Procedures Used |
|---|---|
| Branches | `usp_Branch_Get`, `usp_Branch_Add`, `usp_Branch_Update`, `usp_Branch_Delete` |
| Tracks | `usp_Track_Get`, `usp_Track_Add`, `usp_Track_Update`, `usp_Track_Delete` |
| Branch–Track Links | `usp_Contain_Get`, `usp_Contain_Add`, `usp_Contain_Delete` |
| Courses | `GetCourses`, `AddCourse`, `UpdateCourse`, `DeleteCourse` |
| Track–Course Links | `GetTrackCourses`, `AssignCourseToTrack`, `RemoveCourseFromTrack` |
| Topics | `GetTopics`, `SP_Report_CourseTopics`, `AddTopic`, `UpdateTopic`, `DeleteTopic` |
| Questions & Choices | `SP_GetAllQuestions`, `SP_GetQuestionByID`, `SP_InsertQuestion` (TVP `dbo.QuestionChoices`), `SP_UpdateQuestion` (4 params), `SP_UpdateChoice`, `SP_DeleteQuestion` |
| Students | `usp_AddStudent`, `usp_get_student`, `usp_update_password`, `usp_drop_student_course` |
| Instructors | `usp_Instructor_Register`, `GetInstructorCourses`, `AssignInstructorToCourse`, `RemoveInstructorFromCourse` |
| Exams & Reports | `GenerateExam`, `SubmitAnswers`, `CorrectExam`, `SP_Report_ExamQuestions`, `SP_Report_StudentExamAnswers` |

---

## New Procedures Added in `procedures.sql`

Run [procedures.sql](procedures.sql) on your Azure SQL database (`ITIExamsDB`). It uses `CREATE OR ALTER PROCEDURE` and does not modify any tables or existing procedures.

| Procedure | Parameters | Returned Columns |
|---|---|---|
| `SP_GetServerTime` | *(none)* | `ServerTime` (`datetime2(0)`) |
| `SP_GetStudentByEmail` | `@Email nvarchar(150)` | `StudentID`, `FName`, `LName`, `Email`, `DateOfBirth`, `Status`, `PasswordHash`, `BranchID`, `TrackID`, `BranchName`, `TrackName` |
| `SP_GetInstructorByEmail` | `@Email nvarchar(150)` | `InstructorID`, `FName`, `LName`, `Email`, `Phone`, `Status`, `PasswordHash`, `BranchID`, `TrackID`, `BranchName`, `TrackName` |
| `SP_UpdateInstructorPassword` | `@InstructorID int`, `@OldHash nvarchar(256)`, `@NewHash nvarchar(256)` | *(none)* |
| `SP_ResetStudentPassword` | `@StudentID int`, `@NewHash nvarchar(256)` | *(none)* |
| `SP_ResetInstructorPassword` | `@InstructorID int`, `@NewHash nvarchar(256)` | *(none)* |
| `SP_GetAccountsForPasswordInit` | *(none)* | `Role`, `AccountID`, `FullName`, `Email`, `PasswordHash` |
| `SP_GetAllTrackCourses` | *(none)* | `TrackID`, `TrackName`, `CourseID`, `CourseName` |
| `SP_GetQuestionsByCourse` | `@CourseID int` | `QuestionID`, `Text`, `Type`, `Points`, `CourseID` |
| `SP_GetChoicesByQuestion` | `@QuestionID int` | `QuestionID`, `Label`, `Text`, `IsCorrect` |
| `SP_EnrollStudent` | `@StudentID int`, `@CourseID int` | *(none)* |
| `SP_GetStudentEnrollments` | *(none)* | `StudentID`, `StudentName`, `Email`, `CourseID`, `CourseName` |
| `SP_GetAllInstructors` | *(none)* | `InstructorID`, `FName`, `LName`, `Email`, `Phone`, `Status`, `BranchID`, `BranchName`, `TrackID`, `TrackName` |
| `SP_GetInstructorCoursesAll` | *(none)* | `InstructorID`, `InstructorName`, `Email`, `CourseID`, `CourseName` |
| `SP_GetAllExams` | *(none)* | `ExamID`, `ExamName`, `TotalPoints`, `StartDate`, `EndDate`, `CourseID`, `CourseName`, `QuestionCount`, `SubmissionCount` |
| `SP_CreateExam` | `@ExamName nvarchar(100)`, `@CourseID int`, `@StartDate datetime2(0)`, `@EndDate datetime2(0)` | `ExamID` |
| `SP_DeleteExam` | `@ExamID int` | *(none)* |
| `SP_GetCourseQuestionCounts` | `@CourseID int` | `MCQCount`, `TFCount` (matches `GenerateExam` validity rule) |
| `SP_GetExamQuestionsForInstructor` | `@ExamID int` | `QuestionID`, `Text`, `Type`, `Points`, `Label`, `ChoiceText`, `IsCorrect` |
| `SP_GetExamGrades` | `@ExamID int` | `StudentID`, `FName`, `LName`, `Email`, `Grade`, `TotalPoints`, `SubmissionStatus` (`Upcoming` / `Pending` / `Submitted` / `Missed` / `Expired`) |
| `SP_SaveDraftAnswer` | `@StudentID int`, `@ExamID int`, `@QuestionID int`, `@StudentAnswer char(1) = NULL` | `QuestionID`, `StudentAnswer`, `SavedAt` — persists selected/cleared answer immediately while `student_exam.Grade IS NULL` |
| `SP_GetStudentDraftAnswers` | `@StudentID int`, `@ExamID int` | `QuestionID`, `StudentAnswer` — restores saved answers on page reload/resume |
| `SP_FinalizeExamSubmission` | `@StudentID int`, `@ExamID int`, `@AnswersJson nvarchar(max) = NULL`, `@IsAutoSubmit bit = 0` | `AlreadySubmitted`, `ResultsVisible`, `EndDate`, `Grade` (`NULL` before `EndDate`), `TotalPoints`, `ServerTime` — idempotent; merges payload with saved answers, fills unanswered `NULL`, calls `CorrectExam`; 60s network grace for auto-submit only |
| `SP_RecordMissedExams` | `@ExamID int = NULL`, `@StudentID int = NULL` | `RecordedCount` — grades abandoned drafts (`Grade IS NULL`) after `EndDate` via `CorrectExam`, records grade `0` + `NULL` answers only when no `student_exam` row exists, and never touches already-graded submissions |
| `SP_GetStudentExams` | `@StudentID int` | `ExamID`, `ExamName`, `CourseID`, `CourseName`, `TotalPoints`, `StartDate`, `EndDate`, `QuestionCount`, `Grade` (`NULL` before `EndDate`), `HasSubmitted` (only when `Grade IS NOT NULL`), `HasAttempt`, `IsAfterEnd`, `ServerTime`, `ExamStatus` (`Upcoming` / `Open` / `Submitted` / `Missed` / `Expired`) |
| `SP_GetStudentExamReview` | `@ExamID int`, `@StudentID int` | Result Set 1: `ExamID`, `ExamName`, `CourseName`, `EndDate`, `TotalPoints`, `Grade`, `ServerTime` (throws `52040` before `EndDate`). Result Set 2: `QuestionID`, `QuestionText`, `Type`, `Points`, `Label`, `ChoiceText`, `IsCorrectChoice`, `StudentAnswer`, `StudentAnswerText`, `CorrectAnswer`, `CorrectAnswerText`, `IsCorrect`, `EarnedPoints` |

## Notes on Existing Procedures
- `SP_InsertQuestion` and `SP_UpdateQuestion` use `@text nvarchar(200)` while `Question.Text` is `nvarchar(1000)` — UI caps input at 200 characters.
- `SP_UpdateChoice` blocks unchecking the currently correct choice directly (`50030`) — `db.py` updates the newly-correct choice first so SQL flips the old one automatically.
- `AddCourse`, `AddTopic`, `DeleteCourse`, `AssignCourseToTrack`, and `AssignInstructorToCourse` use `PRINT` instead of `THROW` — `db.py` converts those into clear `ValueError` messages for the UI.
- `usp_AddStudent` and `usp_update_acadmic_info` reference `Branch_Track` (works on default case-insensitive collations).
