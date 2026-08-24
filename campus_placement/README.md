# Campus Placement Management System

A traditional server-rendered web application for managing college placements, built with
**Python Flask**, **HTML5/CSS3**, and **SQLite**.

Two portals are provided:

- **Student** — register, maintain a profile, upload a resume, browse companies and job
  vacancies, apply to jobs, track application status, view notifications and placement results.
- **Admin** — manage companies and job postings, review registered students, accept/reject
  applications (with automatic student notifications), and publish placement results.

## Tech Stack

- Frontend: HTML5, CSS3, vanilla JavaScript (no frameworks, no build step)
- Backend: Python 3, Flask
- Database: SQLite, accessed via Python's built-in `sqlite3` module
- Auth: Flask sessions, passwords hashed with Werkzeug's `generate_password_hash`

## Project Structure

```
campus_placement/
├── app.py                 Flask routes / application logic
├── database.py             Schema creation + sample data seeding
├── requirements.txt
├── placement.db            SQLite database (created by database.py)
├── templates/               Jinja2 HTML templates
├── static/
│   ├── css/style.css
│   ├── js/script.js         Form validation, search, modals, confirmations
│   ├── js/charts.js         Canvas-based admin dashboard charts
│   ├── images/
│   └── uploads/              Uploaded PDF resumes
└── README.md
```

## Running the Project (VS Code / local machine)

**Step 1 — Install Python 3** (3.9+ recommended) from https://python.org if not already installed.

**Step 2 — Open the project in VS Code**, with `campus_placement/` as the working folder.

**Step 3 — Create a virtual environment**

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

**Step 4 — Install dependencies**

```bash
pip install -r requirements.txt
```

**Step 5 — Initialize the database**

```bash
python database.py
```

This creates `placement.db` with all required tables (students, admins, companies, jobs,
applications, notifications, placement_results) and inserts sample companies, jobs, students,
applications, notifications and placement results. Re-running this command wipes and
recreates the database from scratch.

**Step 6 — Run the Flask app**

```bash
python app.py
```

**Step 7 — Open the app** at the URL printed in the terminal (typically
`http://127.0.0.1:5000/`).

## Demo Credentials

| Role    | Username   | Password    |
|---------|------------|-------------|
| Student | `student1` | `student123` |
| Admin   | `admin`    | `admin123`   |

**As a Student:** open the home page → "Student Login" → sign in with `student1` /
`student123` → the dashboard shows companies, jobs, applications and notifications. New
students can self-register from "Student Registration".

**As an Admin:** open the home page → "Admin Login" → sign in with `admin` / `admin123` →
manage companies, jobs, students, applications and placement results from the sidebar.

## Notes

- Resumes must be PDF files; they are stored in `static/uploads/` and the filename is saved
  in the `students.resume` column.
- A student can apply to a given job only once — this is enforced both at the database level
  (a unique constraint on `(student_id, job_id)`) and in the application route.
- Accepting or rejecting an application automatically inserts a row into `notifications` for
  the affected student.
- All SQL queries use parameterized statements (`?` placeholders) to prevent SQL injection.
