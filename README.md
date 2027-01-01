# ITI Examination System
### Database Design & SQL Server Development Project

A comprehensive examination management system built around a relational SQL Server database, focusing on database architecture, advanced SQL development, stored procedures, data integrity, and reporting.

Developed collaboratively as part of the Information Technology Institute (ITI) training program.

---

## 🎯 Project Overview

The ITI Examination System is a database-driven application designed to manage the academic and examination processes of an educational institution.

The primary focus of this project is **Database Engineering**, covering the design, implementation, and management of a relational database using Microsoft SQL Server and T-SQL.

The database handles different operational areas, including:

- Organizational structure and branch management.
- Tracks, courses, and topics.
- Students and instructors.
- Question bank and answer choices.
- Examination creation and management.
- Student exam attempts, answers, and grading.
- Database reporting and information retrieval.

A Python-based application was also developed to demonstrate and interact with the database functionality.

---

## 🗄️ Database Design & Architecture

The database was designed using Microsoft SQL Server, with emphasis on relational modeling, data integrity, and structured data management.

### Key Database Components

- **Relational Database Design:** Tables, Primary Keys, Foreign Keys, and relationships.
- **Entity Relationship Diagram (ERD):** Visual representation of database entities and their relationships.
- **Database Mapping:** Mapping the relational structure and database relationships.
- **Data Integrity:** Constraints and validation rules to maintain consistent data.
- **Business Logic:** Implementing database operations and business rules using SQL Server.

### Database Diagrams

**Entity Relationship Diagram**

![Database ERD](ERD%20and%20Mapping%20Images/ERD.png)

**Database Mapping**

![Database Mapping](ERD%20and%20Mapping%20Images/Mapping.png)

---

## ⚙️ SQL Server & T-SQL Development

A major part of the project involved implementing database operations and business logic directly within SQL Server.

### Stored Procedures

Stored Procedures are a core component of the project, responsible for handling database operations and centralizing business logic.

They cover several functional areas:

- Branches, tracks, and organizational structure.
- Instructors and instructor assignments.
- Student registration and course enrollment.
- Courses and topics management.
- Question bank and choices management.
- Examination creation and question assignment.
- Student exam attempts and answer submission.
- Answer correction and grading.
- Data retrieval and reporting.

The application communicates with the database through Stored Procedures, helping separate database operations from the application layer.

### Advanced SQL Concepts

The project demonstrates practical implementation of SQL Server concepts, including:

- T-SQL programming.
- Stored Procedures.
- User-Defined Functions.
- Database Constraints.
- Primary and Foreign Keys.
- Transactions and data consistency.
- Table-Valued Parameters (TVPs).
- User-Defined Table Types.
- Database-level validation and business rules.

---

## 📊 Database Reporting

The project includes six report definitions (`.rdl`) covering different aspects of the examination system.

| Report | Description |
|---|---|
| `CourseTopics` | Displays topics associated with courses. |
| `ExamQuestions` | Displays questions included in examinations. |
| `GetStudentsByTrack` | Retrieves students based on their tracks. |
| `InstructorCourses` | Displays courses assigned to instructors. |
| `StudentExamAnswers` | Presents students' answers to exam questions. |
| `StudentGrades` | Presents student examination grades. |

These reports demonstrate the use of structured database queries to retrieve and present meaningful information.

---

## 📚 Project Documentation

Technical documentation is included to describe the project and its database implementation.

- [Project Documentation (PDF)](documentation/documentation.pdf)
- [Stored Procedures Documentation](PROCEDURES.md)

---

## 💻 Application Layer

To demonstrate the database functionality, a supporting application was developed using:

- **Python:** Application logic and database integration.
- **Streamlit:** Interactive user interface.

The application supports two main roles:

### Instructor

- Managing academic information.
- Managing questions and choices.
- Creating and managing examinations.
- Accessing organizational and student information.

### Student

- Accessing available examinations.
- Submitting examination answers.
- Viewing examination-related results.

The application serves as an interface for demonstrating the database capabilities, while SQL Server remains the core of the project.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Microsoft SQL Server | Relational database management |
| T-SQL | Database programming |
| Stored Procedures | Database operations and business logic |
| SQL Server Reporting Services (SSRS) | Report definitions |
| Python | Application development |
| Streamlit | User interface |
| Git & GitHub | Version control and collaboration |

---

## 📂 Repository Structure

```text
ITI-Examination-System/
│
├── ERD and Mapping Images/
│   ├── ERD.png
│   └── Mapping.png
│
├── documentation/
│   └── documentation.pdf
│
├── reports/
│   ├── CourseTopics.rdl
│   ├── ExamQuestions.rdl
│   ├── GetStudentsByTrack.rdl
│   ├── InstructorCourses.rdl
│   ├── StudentExamAnswers.rdl
│   └── StudentGrades.rdl
│
├── assets/
├── views/
│
├── .streamlit/
├── app.py
├── auth.py
├── db.py
├── script.sql
├── PROCEDURES.md
├── requirements.txt
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- Microsoft SQL Server.
- SQL Server Management Studio (SSMS).
- Python 3.x.
- Git.

### 1. Clone the Repository

```bash
git clone https://github.com/andooremad/ITI-Examination-System.git

cd ITI-Examination-System
```

### 2. Set Up the Database

1. Open SQL Server Management Studio.
2. Connect to your SQL Server instance.
3. Execute the provided `script.sql` according to the database setup instructions.
4. Verify that the database objects have been created successfully.

### 3. Configure the Application

Create your local environment configuration using `.env.example` as a reference.

Provide the required database connection settings.

Do not commit actual credentials or environment secrets to the repository.

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the Application

```bash
streamlit run app.py
```

---

## 👥 Team Members & Responsibilities

This project was developed collaboratively by a team of five members, with responsibilities divided into five main database modules.

| Team Member | GitHub Profile | Module | Main Responsibilities |
|---|---|---|---|
| **Al-Shimaa Waleed** | [@Shuimaa](https://github.com/Shuimaa) | Structure & Instructors | Branch, Track, Branch_Track, and Instructor CRUD; instructor registration and assignment to branches and tracks. |
| **Wafaa Abdo** | [@wafaaAbdu](https://github.com/wafaaAbdu) | Students | Student and Student_Course CRUD; student registration, course enrollment, and password hashing. |
| **Nourhan Hamdy** | [@Nourhan-Hamdi](https://github.com/Nourhan-Hamdi) | Courses | Course, Topic, Instructor_Course, and Track_Course CRUD; linking courses with tracks and instructors. |
| **Mariam Nazmy** | [@MariamNazmy22](https://github.com/MariamNazmy22) | Question Bank | Managing Question and Choice tables; adding and editing questions and choices with validation. |
| **Andrew Emad** | [@andooremad](https://github.com/andooremad) | Exams | Exam, Exam_Question, Answer, and Student_Exam management; exam generation, answer submission, and correction. |

Each team member contributed to the development of their assigned database module and its integration into the overall examination system.

---

## 📌 Project Highlights

- Comprehensive relational database design.
- SQL Server and advanced T-SQL development.
- Database-centered business logic using Stored Procedures.
- Data integrity and relational constraints.
- Examination management and automated grading workflows.
- Six database reporting definitions.
- Technical documentation and database diagrams.
- Python and Streamlit application integration.

---

**Developed as part of the Information Technology Institute (ITI) training program.**