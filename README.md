# Examination System (Streamlit + Azure SQL)

Lightweight web app built on top of the existing Azure SQL database described in `script.sql`.

## Tech Stack
- **Python**
- **Streamlit** (frontend + backend in one app)
- **pyodbc** (`ODBC Driver 18 for SQL Server`)
- **bcrypt** (password hashing)
- **python-dotenv** (`.env` configuration)

No separate API server, no ORM, and no DDL executed by the app.

## Project Structure
```text
├── app.py                     # Entry point, auth guard, role-based navigation
├── auth.py                    # bcrypt helpers & CHANGE_ME placeholder check
├── db.py                      # ALL database access (one function per operation)
├── views/
│   ├── login_register.py      # Student & Instructor login / registration
│   ├── instructor_org.py      # Branches, Tracks, Branch-Track, Courses, Track-Course, Topics
│   ├── instructor_questions.py# Question bank & choices (MCQ A-D, TF A-B)
│   ├── instructor_people.py   # Student enrollments & instructor course assignments
│   ├── instructor_exams.py    # Create exams, generate questions, grades & answers
│   └── student_exams.py       # My Exams, take exam in time window, submit once, grade
├── requirements.txt
├── .env.example
├── PROCEDURES.md              # Full list of TODO stored procedures & mismatches
└── script.sql                 # Your existing Azure SQL schema & procedures
```

## Prerequisites
1. **Python 3.10+** installed.
2. **Microsoft ODBC Driver 18 for SQL Server** installed on your machine.
   - Windows: download from Microsoft's "ODBC Driver for SQL Server" page.
   - Verify in PowerShell: `Get-OdbcDriver -Name "ODBC Driver 18 for SQL Server"`
3. Your IP address allowed in the **Azure SQL firewall** rules.

## Setup & Run Steps
1. Open a terminal in this project folder.
2. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Create `.env` from `.env.example` and paste your Azure SQL connection string:
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` and fill in `YOUR_SERVER`, `YOUR_DATABASE`, `YOUR_USERNAME`, and `YOUR_PASSWORD`.
5. Run the Streamlit app:
   ```powershell
   streamlit run app.py
   ```
6. Open the local URL printed by Streamlit (usually `http://localhost:8501`).

## Notes on Sample Users & Time Zone
- **Sample users** whose `PasswordHash` contains `CHANGE_ME` are blocked from logging in. Register a new Student or Instructor account from the **Register** tab.
- **Exam window time** is evaluated using SQL Server's `SYSDATETIME()` (UTC by default on Azure SQL). The app prints the current database server time on both the Exams and My Exams pages so you can pick accurate `StartDate` / `EndDate` values.
- **Existing procedures used right now**:
  - `usp_AddStudent`
  - `SP_GetAllQuestions`
  - `SP_GetQuestionByID`
  - `SP_InsertChoice`
  - `SP_UpdateChoice`
  - `SP_UpdateQuestion`
  - `SP_DeleteQuestion`
- See `PROCEDURES.md` for all temporary queries waiting on stored procedures (and minor parameter-length mismatches spotted in existing procedures).
