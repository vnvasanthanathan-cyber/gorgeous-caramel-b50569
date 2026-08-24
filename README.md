# Campus Placement Management System

A final-year-project-style Campus Placement Management System: a traditional server-rendered
Flask web app (not a Netlify/JAMstack app) that lives in this repository under
[`campus_placement/`](./campus_placement).

Students register, build a profile, upload a resume, browse recruiting companies and job
vacancies, apply to jobs, and track application status and notifications. Admins manage
companies and jobs, review applications, accept or reject them (which notifies the student),
and publish placement results.

## Technology

- **Frontend:** HTML5, CSS3, vanilla JavaScript (no React/Vue/build tooling)
- **Backend:** Python 3 + Flask
- **Database:** SQLite via Python's built-in `sqlite3` module

## Running locally

See [`campus_placement/README.md`](./campus_placement/README.md) for full setup steps. Quick
start:

```bash
cd campus_placement
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python database.py   # creates and seeds placement.db
python app.py         # runs the Flask dev server
```

Demo logins: student `student1` / `student123`, admin `admin` / `admin123`.

## Note on hosting

This project intentionally does not use Netlify Functions or Netlify Database. It was built
per an explicit requirement to be a self-contained Python Flask + SQLite application, run
locally (e.g. in VS Code) rather than deployed as a static/serverless Netlify site.
