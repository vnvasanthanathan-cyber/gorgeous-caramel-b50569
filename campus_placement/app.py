"""
app.py
Campus Placement Management System - Flask backend.

Run:
    python database.py   # one-time DB setup (also auto-runs on first request)
    python app.py
"""

import os
import re
from datetime import datetime, date

from flask import (
    Flask, render_template, request, redirect, url_for, session, flash, send_from_directory, abort
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

import database
from database import get_connection, init_db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_RESUME_EXTENSIONS = {"pdf"}

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "campus-placement-dev-secret-key")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB max upload

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
if not os.path.exists(database.DB_PATH):
    init_db()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[6-9]\d{9}$")


def allowed_resume(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_RESUME_EXTENSIONS


def login_required_student(view):
    def wrapped(*args, **kwargs):
        if "student_id" not in session:
            flash("Please login to continue.", "error")
            return redirect(url_for("student_login"))
        return view(*args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


def login_required_admin(view):
    def wrapped(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please login as admin to continue.", "error")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


def create_notification(conn, student_id, message, notification_type):
    conn.execute(
        """INSERT INTO notifications (student_id, message, notification_type, created_at, is_read)
           VALUES (?, ?, ?, ?, 0)""",
        (student_id, message, notification_type, str(date.today())),
    )


def current_student(conn):
    return conn.execute("SELECT * FROM students WHERE id = ?", (session["student_id"],)).fetchone()


# ---------------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Student Registration / Login / Logout
# ---------------------------------------------------------------------------

@app.route("/student/register", methods=["GET", "POST"])
def student_register():
    if request.method == "POST":
        form = request.form
        errors = []

        name = form.get("name", "").strip()
        username = form.get("username", "").strip()
        email = form.get("email", "").strip().lower()
        password = form.get("password", "")
        confirm_password = form.get("confirm_password", "")
        phone = form.get("phone", "").strip()
        dob = form.get("dob", "").strip()
        gender = form.get("gender", "").strip()
        department = form.get("department", "").strip()
        course = form.get("course", "").strip()
        year = form.get("year", "").strip()
        cgpa = form.get("cgpa", "").strip()
        skills = form.get("skills", "").strip()
        linkedin = form.get("linkedin", "").strip()
        github = form.get("github", "").strip()
        address = form.get("address", "").strip()

        required = {
            "Full Name": name, "Username": username, "Email": email,
            "Password": password, "Confirm Password": confirm_password,
            "Phone Number": phone, "Date of Birth": dob, "Gender": gender,
            "Department": department, "Course": course, "Year": year, "CGPA": cgpa,
        }
        for label, value in required.items():
            if not value:
                errors.append(f"{label} is required.")

        if email and not EMAIL_RE.match(email):
            errors.append("Please enter a valid email address.")
        if phone and not PHONE_RE.match(phone):
            errors.append("Please enter a valid 10-digit phone number.")
        if password and confirm_password and password != confirm_password:
            errors.append("Password and Confirm Password do not match.")

        cgpa_value = None
        if cgpa:
            try:
                cgpa_value = float(cgpa)
                if cgpa_value < 0 or cgpa_value > 10:
                    errors.append("CGPA must be between 0 and 10.")
            except ValueError:
                errors.append("CGPA must be a valid number.")

        resume_file = request.files.get("resume")
        resume_filename = None
        if resume_file and resume_file.filename:
            if not allowed_resume(resume_file.filename):
                errors.append("Resume must be a PDF file.")
            else:
                resume_filename = secure_filename(f"{username}_{resume_file.filename}")

        conn = get_connection()
        existing = conn.execute(
            "SELECT id FROM students WHERE username = ? OR email = ?", (username, email)
        ).fetchone()
        if existing:
            errors.append("Username or email is already registered.")

        if errors:
            conn.close()
            for e in errors:
                flash(e, "error")
            return render_template("student_register.html", form=form)

        if resume_file and resume_filename:
            resume_file.save(os.path.join(app.config["UPLOAD_FOLDER"], resume_filename))

        conn.execute(
            """INSERT INTO students
               (name, username, email, password, phone, dob, gender, department, course,
                year, cgpa, skills, linkedin, github, address, resume)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (name, username, email, generate_password_hash(password), phone, dob, gender,
             department, course, year, cgpa_value, skills, linkedin, github, address, resume_filename),
        )
        conn.commit()
        conn.close()

        flash("Registration successful. Please login.", "success")
        return redirect(url_for("student_login"))

    return render_template("student_register.html", form={})


@app.route("/student/login", methods=["GET", "POST"])
def student_login():
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_connection()
        student = conn.execute(
            "SELECT * FROM students WHERE username = ? OR email = ?", (identifier, identifier)
        ).fetchone()
        conn.close()

        if student and check_password_hash(student["password"], password):
            session.clear()
            session["student_id"] = student["id"]
            session["student_name"] = student["name"]
            flash(f"Welcome back, {student['name']}!", "success")
            return redirect(url_for("student_dashboard"))

        flash("Invalid username/email or password.", "error")

    return render_template("student_login.html")


@app.route("/student/logout")
def student_logout():
    session.pop("student_id", None)
    session.pop("student_name", None)
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Student Dashboard / Profile
# ---------------------------------------------------------------------------

@app.route("/student/dashboard")
@login_required_student
def student_dashboard():
    conn = get_connection()
    student = current_student(conn)

    total_companies = conn.execute("SELECT COUNT(*) c FROM companies").fetchone()["c"]
    available_jobs = conn.execute("SELECT COUNT(*) c FROM jobs WHERE status = 'Published'").fetchone()["c"]

    app_counts = conn.execute(
        """SELECT
             COUNT(*) total,
             SUM(CASE WHEN status='Pending' THEN 1 ELSE 0 END) pending,
             SUM(CASE WHEN status='Accepted' THEN 1 ELSE 0 END) accepted,
             SUM(CASE WHEN status='Rejected' THEN 1 ELSE 0 END) rejected
           FROM applications WHERE student_id = ?""",
        (student["id"],),
    ).fetchone()

    recent_applications = conn.execute(
        """SELECT a.applied_date, a.status, j.title AS job_title, c.name AS company_name
           FROM applications a
           JOIN jobs j ON a.job_id = j.id
           JOIN companies c ON j.company_id = c.id
           WHERE a.student_id = ?
           ORDER BY a.id DESC LIMIT 5""",
        (student["id"],),
    ).fetchall()

    unread_count = conn.execute(
        "SELECT COUNT(*) c FROM notifications WHERE student_id = ? AND is_read = 0",
        (student["id"],),
    ).fetchone()["c"]

    conn.close()
    return render_template(
        "student_dashboard.html",
        student=student,
        total_companies=total_companies,
        available_jobs=available_jobs,
        app_counts=app_counts,
        recent_applications=recent_applications,
        unread_count=unread_count,
    )


@app.route("/student/profile", methods=["GET", "POST"])
@login_required_student
def profile():
    conn = get_connection()
    student_id = session["student_id"]

    if request.method == "POST":
        form = request.form
        errors = []
        cgpa = form.get("cgpa", "").strip()
        cgpa_value = None
        if cgpa:
            try:
                cgpa_value = float(cgpa)
                if cgpa_value < 0 or cgpa_value > 10:
                    errors.append("CGPA must be between 0 and 10.")
            except ValueError:
                errors.append("CGPA must be a valid number.")

        phone = form.get("phone", "").strip()
        if phone and not PHONE_RE.match(phone):
            errors.append("Please enter a valid 10-digit phone number.")

        resume_filename = None
        resume_file = request.files.get("resume")
        if resume_file and resume_file.filename:
            if not allowed_resume(resume_file.filename):
                errors.append("Resume must be a PDF file.")
            else:
                resume_filename = secure_filename(f"{session['student_name']}_{resume_file.filename}")

        if errors:
            for e in errors:
                flash(e, "error")
            student = current_student(conn)
            conn.close()
            return render_template("profile.html", student=student, editing=True)

        if resume_file and resume_filename:
            resume_file.save(os.path.join(app.config["UPLOAD_FOLDER"], resume_filename))
            conn.execute("UPDATE students SET resume = ? WHERE id = ?", (resume_filename, student_id))

        conn.execute(
            """UPDATE students SET name=?, phone=?, department=?, course=?, year=?, cgpa=?,
               skills=?, linkedin=?, github=?, address=? WHERE id=?""",
            (form.get("name", "").strip(), phone, form.get("department", "").strip(),
             form.get("course", "").strip(), form.get("year", "").strip(), cgpa_value,
             form.get("skills", "").strip(), form.get("linkedin", "").strip(),
             form.get("github", "").strip(), form.get("address", "").strip(), student_id),
        )
        conn.commit()
        session["student_name"] = form.get("name", "").strip()
        flash("Profile updated successfully.", "success")
        conn.close()
        return redirect(url_for("profile"))

    student = current_student(conn)
    conn.close()
    return render_template("profile.html", student=student, editing=False)


# ---------------------------------------------------------------------------
# Companies
# ---------------------------------------------------------------------------

@app.route("/companies")
@login_required_student
def companies():
    search = request.args.get("q", "").strip()
    industry = request.args.get("industry", "").strip()

    conn = get_connection()
    query = """SELECT c.*,
                      (SELECT COUNT(*) FROM jobs j WHERE j.company_id = c.id AND j.status='Published') AS job_count,
                      (SELECT GROUP_CONCAT(DISTINCT j.salary) FROM jobs j WHERE j.company_id = c.id) AS packages
               FROM companies c WHERE 1=1"""
    params = []
    if search:
        query += " AND c.name LIKE ?"
        params.append(f"%{search}%")
    if industry:
        query += " AND c.industry = ?"
        params.append(industry)
    query += " ORDER BY c.name"

    company_list = conn.execute(query, params).fetchall()
    industries = conn.execute("SELECT DISTINCT industry FROM companies ORDER BY industry").fetchall()
    conn.close()

    return render_template(
        "companies.html", companies=company_list, industries=industries,
        search=search, selected_industry=industry,
    )


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------

@app.route("/jobs")
@login_required_student
def jobs():
    search = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    company_id = request.args.get("company_id", "").strip()

    conn = get_connection()
    query = """SELECT j.*, c.name AS company_name
               FROM jobs j JOIN companies c ON j.company_id = c.id
               WHERE j.status = 'Published'"""
    params = []
    if search:
        query += " AND (j.title LIKE ? OR c.name LIKE ? OR j.skills LIKE ?)"
        params += [f"%{search}%", f"%{search}%", f"%{search}%"]
    if department:
        query += " AND j.department = ?"
        params.append(department)
    if company_id:
        query += " AND j.company_id = ?"
        params.append(company_id)
    query += " ORDER BY j.posted_date DESC"

    job_list = conn.execute(query, params).fetchall()

    applied_job_ids = {
        row["job_id"] for row in conn.execute(
            "SELECT job_id FROM applications WHERE student_id = ?", (session["student_id"],)
        ).fetchall()
    }

    departments = conn.execute("SELECT DISTINCT department FROM jobs ORDER BY department").fetchall()
    company_list = conn.execute("SELECT id, name FROM companies ORDER BY name").fetchall()
    conn.close()

    return render_template(
        "jobs.html", jobs=job_list, departments=departments, companies=company_list,
        applied_job_ids=applied_job_ids, search=search,
        selected_department=department, selected_company=company_id,
    )


@app.route("/jobs/<int:job_id>")
@login_required_student
def job_details(job_id):
    conn = get_connection()
    job = conn.execute(
        """SELECT j.*, c.name AS company_name, c.description AS company_description
           FROM jobs j JOIN companies c ON j.company_id = c.id WHERE j.id = ?""",
        (job_id,),
    ).fetchone()
    if not job:
        conn.close()
        abort(404)

    already_applied = conn.execute(
        "SELECT id FROM applications WHERE student_id = ? AND job_id = ?",
        (session["student_id"], job_id),
    ).fetchone()
    conn.close()

    return render_template("job_details.html", job=job, already_applied=bool(already_applied))


# ---------------------------------------------------------------------------
# Apply / My Applications
# ---------------------------------------------------------------------------

@app.route("/jobs/<int:job_id>/apply", methods=["GET", "POST"])
@login_required_student
def apply(job_id):
    conn = get_connection()
    job = conn.execute(
        """SELECT j.*, c.name AS company_name FROM jobs j
           JOIN companies c ON j.company_id = c.id WHERE j.id = ?""",
        (job_id,),
    ).fetchone()
    if not job:
        conn.close()
        abort(404)

    student = current_student(conn)

    existing = conn.execute(
        "SELECT id FROM applications WHERE student_id = ? AND job_id = ?",
        (student["id"], job_id),
    ).fetchone()
    if existing:
        conn.close()
        flash("You have already applied for this job.", "error")
        return redirect(url_for("job_details", job_id=job_id))

    if request.method == "POST":
        resume_file = request.files.get("resume")
        resume_filename = student["resume"]
        if resume_file and resume_file.filename:
            if not allowed_resume(resume_file.filename):
                flash("Resume must be a PDF file.", "error")
                conn.close()
                return render_template("apply.html", job=job, student=student)
            resume_filename = secure_filename(f"{student['username']}_{resume_file.filename}")
            resume_file.save(os.path.join(app.config["UPLOAD_FOLDER"], resume_filename))
            conn.execute("UPDATE students SET resume = ? WHERE id = ?", (resume_filename, student["id"]))

        try:
            conn.execute(
                """INSERT INTO applications (student_id, job_id, applied_date, status)
                   VALUES (?, ?, ?, 'Pending')""",
                (student["id"], job_id, str(date.today())),
            )
            conn.commit()
        except Exception:
            flash("You have already applied for this job.", "error")
            conn.close()
            return redirect(url_for("job_details", job_id=job_id))

        conn.close()
        flash("Application submitted successfully.", "success")
        return redirect(url_for("my_applications"))

    conn.close()
    return render_template("apply.html", job=job, student=student)


@app.route("/my-applications")
@login_required_student
def my_applications():
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()

    conn = get_connection()
    query = """SELECT a.*, j.title AS job_title, c.name AS company_name
               FROM applications a
               JOIN jobs j ON a.job_id = j.id
               JOIN companies c ON j.company_id = c.id
               WHERE a.student_id = ?"""
    params = [session["student_id"]]
    if search:
        query += " AND c.name LIKE ?"
        params.append(f"%{search}%")
    if status:
        query += " AND a.status = ?"
        params.append(status)
    query += " ORDER BY a.id DESC"

    applications = conn.execute(query, params).fetchall()
    conn.close()
    return render_template("my_applications.html", applications=applications, search=search, selected_status=status)


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------

@app.route("/notifications")
@login_required_student
def notifications():
    conn = get_connection()
    notes = conn.execute(
        "SELECT * FROM notifications WHERE student_id = ? ORDER BY id DESC",
        (session["student_id"],),
    ).fetchall()
    conn.execute(
        "UPDATE notifications SET is_read = 1 WHERE student_id = ?", (session["student_id"],)
    )
    conn.commit()
    conn.close()
    return render_template("notifications.html", notifications=notes)


# ---------------------------------------------------------------------------
# Resume download
# ---------------------------------------------------------------------------

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    if "student_id" not in session and "admin_id" not in session:
        abort(403)
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# ---------------------------------------------------------------------------
# Admin Login / Logout / Dashboard
# ---------------------------------------------------------------------------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_connection()
        admin = conn.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
        conn.close()

        if admin and check_password_hash(admin["password"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            flash("Welcome, admin.", "success")
            return redirect(url_for("admin_dashboard"))

        flash("Invalid admin username or password.", "error")

    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    session.pop("admin_username", None)
    flash("Admin logged out.", "success")
    return redirect(url_for("index"))


@app.route("/admin/dashboard")
@login_required_admin
def admin_dashboard():
    conn = get_connection()

    total_students = conn.execute("SELECT COUNT(*) c FROM students").fetchone()["c"]
    total_companies = conn.execute("SELECT COUNT(*) c FROM companies").fetchone()["c"]
    total_jobs = conn.execute("SELECT COUNT(*) c FROM jobs").fetchone()["c"]

    app_counts = conn.execute(
        """SELECT COUNT(*) total,
                  SUM(CASE WHEN status='Pending' THEN 1 ELSE 0 END) pending,
                  SUM(CASE WHEN status='Accepted' THEN 1 ELSE 0 END) accepted,
                  SUM(CASE WHEN status='Rejected' THEN 1 ELSE 0 END) rejected
           FROM applications"""
    ).fetchone()

    placed_students = conn.execute(
        "SELECT COUNT(DISTINCT student_id) c FROM placement_results WHERE selection_status = 'Selected'"
    ).fetchone()["c"]

    company_wise = conn.execute(
        """SELECT c.name, COUNT(a.id) AS total
           FROM companies c
           LEFT JOIN jobs j ON j.company_id = c.id
           LEFT JOIN applications a ON a.job_id = j.id
           GROUP BY c.id ORDER BY c.name"""
    ).fetchall()

    placement_stats = conn.execute(
        """SELECT selection_status, COUNT(*) AS total FROM placement_results GROUP BY selection_status"""
    ).fetchall()

    conn.close()
    return render_template(
        "admin_dashboard.html",
        total_students=total_students,
        total_companies=total_companies,
        total_jobs=total_jobs,
        app_counts=app_counts,
        placed_students=placed_students,
        company_wise=company_wise,
        placement_stats=placement_stats,
    )


# ---------------------------------------------------------------------------
# Admin - Manage Companies
# ---------------------------------------------------------------------------

@app.route("/admin/companies", methods=["GET", "POST"])
@login_required_admin
def admin_companies():
    conn = get_connection()

    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            conn.execute(
                "INSERT INTO companies (name, description, location, industry, website) VALUES (?, ?, ?, ?, ?)",
                (request.form.get("name", "").strip(), request.form.get("description", "").strip(),
                 request.form.get("location", "").strip(), request.form.get("industry", "").strip(),
                 request.form.get("website", "").strip()),
            )
            conn.commit()
            flash("Company added successfully.", "success")
        elif action == "edit":
            conn.execute(
                "UPDATE companies SET name=?, description=?, location=?, industry=?, website=? WHERE id=?",
                (request.form.get("name", "").strip(), request.form.get("description", "").strip(),
                 request.form.get("location", "").strip(), request.form.get("industry", "").strip(),
                 request.form.get("website", "").strip(), request.form.get("company_id")),
            )
            conn.commit()
            flash("Company updated successfully.", "success")
        elif action == "delete":
            conn.execute("DELETE FROM companies WHERE id = ?", (request.form.get("company_id"),))
            conn.commit()
            flash("Company deleted.", "success")
        conn.close()
        return redirect(url_for("admin_companies"))

    search = request.args.get("q", "").strip()
    query = "SELECT * FROM companies WHERE 1=1"
    params = []
    if search:
        query += " AND name LIKE ?"
        params.append(f"%{search}%")
    query += " ORDER BY name"
    company_list = conn.execute(query, params).fetchall()
    conn.close()
    return render_template("admin_companies.html", companies=company_list, search=search)


# ---------------------------------------------------------------------------
# Admin - Manage Jobs
# ---------------------------------------------------------------------------

@app.route("/admin/jobs", methods=["GET", "POST"])
@login_required_admin
def admin_jobs():
    conn = get_connection()

    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            conn.execute(
                """INSERT INTO jobs (company_id, title, description, location, salary, vacancies,
                   skills, minimum_cgpa, department, experience, deadline, posted_date, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Published')""",
                (request.form.get("company_id"), request.form.get("title", "").strip(),
                 request.form.get("description", "").strip(), request.form.get("location", "").strip(),
                 request.form.get("salary", "").strip(), request.form.get("vacancies") or 1,
                 request.form.get("skills", "").strip(), request.form.get("minimum_cgpa") or 0,
                 request.form.get("department", "").strip(), request.form.get("experience", "").strip(),
                 request.form.get("deadline", "").strip(), str(date.today())),
            )
            conn.commit()

            company_name = conn.execute(
                "SELECT name FROM companies WHERE id = ?", (request.form.get("company_id"),)
            ).fetchone()["name"]
            students = conn.execute("SELECT id FROM students").fetchall()
            for s in students:
                create_notification(
                    conn, s["id"],
                    f"A new job vacancy has been posted by {company_name}.",
                    "new_job",
                )
            conn.commit()
            flash("Job added successfully.", "success")

        elif action == "edit":
            conn.execute(
                """UPDATE jobs SET company_id=?, title=?, description=?, location=?, salary=?,
                   vacancies=?, skills=?, minimum_cgpa=?, department=?, experience=?, deadline=?
                   WHERE id=?""",
                (request.form.get("company_id"), request.form.get("title", "").strip(),
                 request.form.get("description", "").strip(), request.form.get("location", "").strip(),
                 request.form.get("salary", "").strip(), request.form.get("vacancies") or 1,
                 request.form.get("skills", "").strip(), request.form.get("minimum_cgpa") or 0,
                 request.form.get("department", "").strip(), request.form.get("experience", "").strip(),
                 request.form.get("deadline", "").strip(), request.form.get("job_id")),
            )
            conn.commit()
            flash("Job updated successfully.", "success")

        elif action == "delete":
            conn.execute("DELETE FROM jobs WHERE id = ?", (request.form.get("job_id"),))
            conn.commit()
            flash("Job deleted.", "success")

        elif action == "toggle_status":
            job = conn.execute("SELECT status FROM jobs WHERE id = ?", (request.form.get("job_id"),)).fetchone()
            new_status = "Unpublished" if job["status"] == "Published" else "Published"
            conn.execute("UPDATE jobs SET status = ? WHERE id = ?", (new_status, request.form.get("job_id")))
            conn.commit()
            flash(f"Job marked as {new_status}.", "success")

        conn.close()
        return redirect(url_for("admin_jobs"))

    search = request.args.get("q", "").strip()
    query = """SELECT j.*, c.name AS company_name FROM jobs j JOIN companies c ON j.company_id = c.id WHERE 1=1"""
    params = []
    if search:
        query += " AND (j.title LIKE ? OR c.name LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    query += " ORDER BY j.id DESC"
    job_list = conn.execute(query, params).fetchall()
    company_list = conn.execute("SELECT id, name FROM companies ORDER BY name").fetchall()
    conn.close()
    return render_template("admin_jobs.html", jobs=job_list, companies=company_list, search=search)


# ---------------------------------------------------------------------------
# Admin - View Students
# ---------------------------------------------------------------------------

@app.route("/admin/students", methods=["GET", "POST"])
@login_required_admin
def admin_students():
    conn = get_connection()

    if request.method == "POST" and request.form.get("action") == "delete":
        conn.execute("DELETE FROM students WHERE id = ?", (request.form.get("student_id"),))
        conn.commit()
        conn.close()
        flash("Student deleted.", "success")
        return redirect(url_for("admin_students"))

    search = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    query = "SELECT * FROM students WHERE 1=1"
    params = []
    if search:
        query += " AND (name LIKE ? OR email LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if department:
        query += " AND department = ?"
        params.append(department)
    query += " ORDER BY name"
    student_list = conn.execute(query, params).fetchall()
    departments = conn.execute("SELECT DISTINCT department FROM students ORDER BY department").fetchall()
    conn.close()
    return render_template("admin_students.html", students=student_list, departments=departments,
                            search=search, selected_department=department)


# ---------------------------------------------------------------------------
# Admin - Applications
# ---------------------------------------------------------------------------

@app.route("/admin/applications", methods=["GET", "POST"])
@login_required_admin
def admin_applications():
    conn = get_connection()

    if request.method == "POST":
        action = request.form.get("action")
        application_id = request.form.get("application_id")
        application = conn.execute(
            """SELECT a.*, j.title AS job_title, c.name AS company_name, s.name AS student_name
               FROM applications a
               JOIN jobs j ON a.job_id = j.id
               JOIN companies c ON j.company_id = c.id
               JOIN students s ON a.student_id = s.id
               WHERE a.id = ?""",
            (application_id,),
        ).fetchone()

        if application:
            if action == "accept":
                conn.execute("UPDATE applications SET status = 'Accepted' WHERE id = ?", (application_id,))
                create_notification(
                    conn, application["student_id"],
                    f"Congratulations! Your application for {application['job_title']} "
                    f"at {application['company_name']} has been accepted.",
                    "accepted",
                )
                flash(f"Application by {application['student_name']} accepted.", "success")
            elif action == "reject":
                conn.execute("UPDATE applications SET status = 'Rejected' WHERE id = ?", (application_id,))
                create_notification(
                    conn, application["student_id"],
                    f"Your application for {application['job_title']} "
                    f"at {application['company_name']} has been rejected.",
                    "rejected",
                )
                flash(f"Application by {application['student_name']} rejected.", "success")
            conn.commit()

        conn.close()
        return redirect(url_for("admin_applications"))

    search = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    query = """SELECT a.*, s.name AS student_name, s.cgpa AS student_cgpa, s.resume AS student_resume,
                      j.title AS job_title, c.name AS company_name
               FROM applications a
               JOIN students s ON a.student_id = s.id
               JOIN jobs j ON a.job_id = j.id
               JOIN companies c ON j.company_id = c.id
               WHERE 1=1"""
    params = []
    if search:
        query += " AND (s.name LIKE ? OR c.name LIKE ? OR j.title LIKE ?)"
        params += [f"%{search}%", f"%{search}%", f"%{search}%"]
    if status:
        query += " AND a.status = ?"
        params.append(status)
    query += " ORDER BY a.id DESC"
    applications = conn.execute(query, params).fetchall()

    job_stats = conn.execute(
        """SELECT j.id, j.title, c.name AS company_name, j.vacancies,
                  COUNT(a.id) AS total_applications,
                  SUM(CASE WHEN a.status='Pending' THEN 1 ELSE 0 END) pending,
                  SUM(CASE WHEN a.status='Accepted' THEN 1 ELSE 0 END) accepted,
                  SUM(CASE WHEN a.status='Rejected' THEN 1 ELSE 0 END) rejected
           FROM jobs j
           JOIN companies c ON j.company_id = c.id
           LEFT JOIN applications a ON a.job_id = j.id
           GROUP BY j.id ORDER BY total_applications DESC"""
    ).fetchall()

    accepted_students = conn.execute(
        """SELECT s.name, s.email, s.cgpa, s.resume, a.status, j.title AS job_title, c.name AS company_name
           FROM applications a
           JOIN students s ON a.student_id = s.id
           JOIN jobs j ON a.job_id = j.id
           JOIN companies c ON j.company_id = c.id
           WHERE a.status = 'Accepted'
           ORDER BY a.id DESC"""
    ).fetchall()

    conn.close()
    return render_template(
        "admin_applications.html", applications=applications, search=search, selected_status=status,
        job_stats=job_stats, accepted_students=accepted_students,
    )


# ---------------------------------------------------------------------------
# Admin - Placement Results
# ---------------------------------------------------------------------------

@app.route("/admin/placement-results", methods=["GET", "POST"])
@login_required_admin
def placement_results():
    conn = get_connection()

    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            conn.execute(
                """INSERT INTO placement_results
                   (student_id, company_id, job_id, package, selection_status, joining_date)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (request.form.get("student_id"), request.form.get("company_id"),
                 request.form.get("job_id") or None, request.form.get("package", "").strip(),
                 request.form.get("selection_status"), request.form.get("joining_date", "").strip() or None),
            )
            conn.commit()
            flash("Placement result added.", "success")
        elif action == "update":
            conn.execute(
                """UPDATE placement_results SET package=?, selection_status=?, joining_date=? WHERE id=?""",
                (request.form.get("package", "").strip(), request.form.get("selection_status"),
                 request.form.get("joining_date", "").strip() or None, request.form.get("result_id")),
            )
            conn.commit()
            flash("Placement result updated.", "success")
        elif action == "delete":
            conn.execute("DELETE FROM placement_results WHERE id = ?", (request.form.get("result_id"),))
            conn.commit()
            flash("Placement result deleted.", "success")

        conn.close()
        return redirect(url_for("placement_results"))

    results = conn.execute(
        """SELECT pr.*, s.name AS student_name, c.name AS company_name, j.title AS job_title
           FROM placement_results pr
           JOIN students s ON pr.student_id = s.id
           JOIN companies c ON pr.company_id = c.id
           LEFT JOIN jobs j ON pr.job_id = j.id
           ORDER BY pr.id DESC"""
    ).fetchall()
    students = conn.execute("SELECT id, name FROM students ORDER BY name").fetchall()
    company_list = conn.execute("SELECT id, name FROM companies ORDER BY name").fetchall()
    job_list = conn.execute("SELECT id, title, company_id FROM jobs ORDER BY title").fetchall()
    conn.close()

    return render_template(
        "placement_results.html", results=results, students=students,
        companies=company_list, jobs=job_list,
    )


# ---------------------------------------------------------------------------
# Student - view own placement result (surfaced within dashboard/profile)
# ---------------------------------------------------------------------------

@app.route("/my-placement-result")
@login_required_student
def my_placement_result():
    conn = get_connection()
    results = conn.execute(
        """SELECT pr.*, c.name AS company_name, j.title AS job_title
           FROM placement_results pr
           JOIN companies c ON pr.company_id = c.id
           LEFT JOIN jobs j ON pr.job_id = j.id
           WHERE pr.student_id = ?
           ORDER BY pr.id DESC""",
        (session["student_id"],),
    ).fetchall()
    conn.close()
    return render_template("my_placement_result.html", results=results)


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


@app.context_processor
def inject_globals():
    return {"current_year": datetime.now().year}


if __name__ == "__main__":
    app.run(debug=True)
