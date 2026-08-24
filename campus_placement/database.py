"""
database.py
Creates the SQLite database (placement.db), all tables, and seeds sample data.

Run directly to (re)initialize the database:
    python database.py
"""

import os
import sqlite3
from datetime import date, timedelta
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "placement.db")


def get_connection():
    """Return a new SQLite connection with foreign keys enabled and Row access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    phone TEXT,
    dob TEXT,
    gender TEXT,
    department TEXT,
    course TEXT,
    year TEXT,
    cgpa REAL,
    skills TEXT,
    linkedin TEXT,
    github TEXT,
    address TEXT,
    resume TEXT
);

CREATE TABLE IF NOT EXISTS admins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    location TEXT,
    industry TEXT,
    website TEXT
);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    location TEXT,
    salary TEXT,
    vacancies INTEGER DEFAULT 1,
    skills TEXT,
    minimum_cgpa REAL DEFAULT 0,
    department TEXT,
    experience TEXT,
    deadline TEXT,
    posted_date TEXT,
    status TEXT DEFAULT 'Published',
    FOREIGN KEY (company_id) REFERENCES companies (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    job_id INTEGER NOT NULL,
    applied_date TEXT,
    status TEXT DEFAULT 'Pending',
    remarks TEXT,
    FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES jobs (id) ON DELETE CASCADE,
    UNIQUE (student_id, job_id)
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    notification_type TEXT,
    created_at TEXT,
    is_read INTEGER DEFAULT 0,
    FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS placement_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    company_id INTEGER NOT NULL,
    job_id INTEGER,
    package TEXT,
    selection_status TEXT DEFAULT 'Waiting List',
    joining_date TEXT,
    FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE,
    FOREIGN KEY (company_id) REFERENCES companies (id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES jobs (id) ON DELETE SET NULL
);
"""


def init_db():
    fresh = not os.path.exists(DB_PATH)
    conn = get_connection()
    conn.executescript(SCHEMA)
    conn.commit()
    if fresh:
        seed_data(conn)
    conn.close()


def seed_data(conn):
    today = date.today()

    # Admin
    conn.execute(
        "INSERT INTO admins (username, password) VALUES (?, ?)",
        ("admin", generate_password_hash("admin123")),
    )

    # Companies
    companies = [
        ("TCS", "Tata Consultancy Services - a global leader in IT services and consulting.", "Mumbai", "IT Services", "https://www.tcs.com"),
        ("Infosys", "Infosys is a global digital services and consulting company.", "Bangalore", "IT Services", "https://www.infosys.com"),
        ("Wipro", "Wipro provides IT, consulting and business process services.", "Bangalore", "IT Services", "https://www.wipro.com"),
        ("Accenture", "Accenture is a global professional services company.", "Hyderabad", "Consulting", "https://www.accenture.com"),
        ("Cognizant", "Cognizant is a multinational IT services and consulting company.", "Chennai", "IT Services", "https://www.cognizant.com"),
        ("Zoho", "Zoho builds a suite of business, productivity and collaboration software.", "Chennai", "Software Product", "https://www.zoho.com"),
    ]
    cur = conn.executemany(
        "INSERT INTO companies (name, description, location, industry, website) VALUES (?, ?, ?, ?, ?)",
        companies,
    )
    conn.commit()

    company_rows = conn.execute("SELECT id, name FROM companies").fetchall()
    company_id = {row["name"]: row["id"] for row in company_rows}

    # Jobs
    jobs = [
        (company_id["TCS"], "Software Developer", "Design, build and maintain enterprise software applications.", "Mumbai", "6-8 LPA", 10, "Java, SQL, Problem Solving", 6.0, "Computer Science", "0-1 years", str(today + timedelta(days=20)), str(today)),
        (company_id["Infosys"], "Python Developer", "Develop backend services and REST APIs using Python.", "Bangalore", "5-7 LPA", 8, "Python, Flask, Django, SQL", 6.5, "Computer Science", "0-2 years", str(today + timedelta(days=15)), str(today)),
        (company_id["Wipro"], "Java Developer", "Build scalable backend systems using Java and Spring Boot.", "Pune", "5-6.5 LPA", 6, "Java, Spring Boot, SQL", 6.0, "Computer Science", "0-1 years", str(today + timedelta(days=25)), str(today)),
        (company_id["Accenture"], "Web Developer", "Develop and maintain responsive web applications.", "Hyderabad", "4.5-6 LPA", 12, "HTML, CSS, JavaScript, React", 6.0, "Information Technology", "0-1 years", str(today + timedelta(days=18)), str(today)),
        (company_id["Cognizant"], "Data Analyst", "Analyze business data and build actionable reports.", "Chennai", "5-6 LPA", 5, "SQL, Excel, Python, Power BI", 6.5, "Computer Science", "0-2 years", str(today + timedelta(days=10)), str(today)),
        (company_id["Zoho"], "UI/UX Designer", "Design intuitive interfaces and user experiences for products.", "Chennai", "5-7 LPA", 4, "Figma, Adobe XD, UI Design", 6.0, "Any Department", "0-1 years", str(today + timedelta(days=30)), str(today)),
        (company_id["TCS"], "Data Analyst", "Work with large datasets to derive business insights.", "Kolkata", "5.5-7 LPA", 6, "Python, SQL, Data Visualization", 6.5, "Computer Science", "0-2 years", str(today + timedelta(days=22)), str(today)),
        (company_id["Zoho"], "Software Developer", "Contribute to Zoho's suite of SaaS business applications.", "Chennai", "6-9 LPA", 8, "Java, Python, SQL, Problem Solving", 7.0, "Computer Science", "0-1 years", str(today + timedelta(days=28)), str(today)),
    ]
    conn.executemany(
        """INSERT INTO jobs
           (company_id, title, description, location, salary, vacancies, skills,
            minimum_cgpa, department, experience, deadline, posted_date)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        jobs,
    )
    conn.commit()

    # Sample students
    students = [
        ("Student One", "student1", "student1@example.com", generate_password_hash("student123"),
         "9876543210", "2003-05-14", "Male", "Computer Science", "B.Tech", "4th Year", 8.2,
         "Python, Flask, SQL, JavaScript", "https://linkedin.com/in/student1", "https://github.com/student1",
         "12 MG Road, Bangalore", None),
        ("Asha Rao", "asharao", "asharao@example.com", generate_password_hash("asha123"),
         "9876500001", "2003-02-10", "Female", "Information Technology", "B.Tech", "4th Year", 7.6,
         "Java, Spring Boot, SQL", "https://linkedin.com/in/asharao", "https://github.com/asharao",
         "45 Anna Salai, Chennai", None),
        ("Rahul Mehta", "rahulm", "rahulm@example.com", generate_password_hash("rahul123"),
         "9876500002", "2002-11-22", "Male", "Computer Science", "B.Sc", "3rd Year", 6.9,
         "HTML, CSS, JavaScript, React", "https://linkedin.com/in/rahulmehta", "https://github.com/rahulmehta",
         "22 Park Street, Kolkata", None),
    ]
    conn.executemany(
        """INSERT INTO students
           (name, username, email, password, phone, dob, gender, department, course, year,
            cgpa, skills, linkedin, github, address, resume)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        students,
    )
    conn.commit()

    student_rows = conn.execute("SELECT id, username FROM students").fetchall()
    student_id = {row["username"]: row["id"] for row in student_rows}
    job_rows = conn.execute("SELECT id, title, company_id FROM jobs").fetchall()

    tcs_dev_job = next(j for j in job_rows if j["title"] == "Software Developer" and j["company_id"] == company_id["TCS"])
    infosys_py_job = next(j for j in job_rows if j["title"] == "Python Developer")
    accenture_web_job = next(j for j in job_rows if j["title"] == "Web Developer")

    applications = [
        (student_id["student1"], tcs_dev_job["id"], str(today), "Accepted", "Strong technical skills"),
        (student_id["student1"], infosys_py_job["id"], str(today), "Pending", None),
        (student_id["asharao"], accenture_web_job["id"], str(today), "Rejected", "Skills mismatch"),
        (student_id["rahulm"], accenture_web_job["id"], str(today), "Pending", None),
    ]
    conn.executemany(
        """INSERT INTO applications (student_id, job_id, applied_date, status, remarks)
           VALUES (?, ?, ?, ?, ?)""",
        applications,
    )
    conn.commit()

    # Notifications
    notifications = [
        (student_id["student1"], "Congratulations! Your application for Software Developer at TCS has been accepted.", "accepted", str(today), 0),
        (student_id["asharao"], "Your application for Web Developer at Accenture has been rejected.", "rejected", str(today), 0),
        (student_id["student1"], "A new job vacancy has been posted by Zoho.", "new_job", str(today), 0),
        (student_id["rahulm"], "A new job vacancy has been posted by Zoho.", "new_job", str(today), 1),
    ]
    conn.executemany(
        """INSERT INTO notifications (student_id, message, notification_type, created_at, is_read)
           VALUES (?, ?, ?, ?, ?)""",
        notifications,
    )
    conn.commit()

    # Placement results
    placement_results = [
        (student_id["student1"], company_id["TCS"], tcs_dev_job["id"], "6.5 LPA", "Selected", str(today + timedelta(days=45))),
        (student_id["asharao"], company_id["Accenture"], accenture_web_job["id"], None, "Not Selected", None),
    ]
    conn.executemany(
        """INSERT INTO placement_results
           (student_id, company_id, job_id, package, selection_status, joining_date)
           VALUES (?, ?, ?, ?, ?, ?)""",
        placement_results,
    )
    conn.commit()

    print("Database initialized and seeded with sample data.")


if __name__ == "__main__":
    if os.path.exists(DB_PATH):
        print(f"Removing existing database at {DB_PATH} to reinitialize...")
        os.remove(DB_PATH)
    init_db()
    print(f"Database ready at {DB_PATH}")
    print("Demo credentials:")
    print("  Student -> username: student1 / password: student123")
    print("  Admin   -> username: admin    / password: admin123")
