# JobBoard - Full Working Job Website

A complete, production-ready job board built with Python Flask, featuring separate employer and candidate accounts, job posting, applications with resume uploads, and a clean Indeed-style interface.

## Features

**For Job Seekers:**
- Browse and search jobs (by title, company, location, type)
- Create candidate account
- Apply to jobs with cover letter + resume upload (PDF/DOC)
- Track application status (pending, reviewed, accepted, rejected)
- Personal dashboard

**For Employers:**
- Create employer account with company name
- Post, edit, delete, pause jobs
- View all applications per job
- Download candidate resumes
- Update application status
- Dashboard with stats

**Public:**
- No login required to browse jobs
- Fast search and filtering
- Mobile-responsive design

## Tech Stack
- Backend: Flask 3.0, Flask-SQLAlchemy, Flask-Login
- Database: SQLite (easy to swap for PostgreSQL)
- Frontend: Jinja2 templates + pure CSS (Indeed-inspired)
- Auth: Secure password hashing with Werkzeug
- File uploads: Resume storage with validation

## Quick Start

1. Install dependencies:
```bash
cd job_website
pip install -r requirements.txt
```

2. Run the app:
```bash
python app.py
```

3. Open http://localhost:5000

The database is auto-created on first run with sample data.

## Demo Accounts
- **Employer:** employer@demo.com / demo123
- **Candidate:** candidate@demo.com / demo123

Sample jobs are pre-loaded.

## Project Structure
```
job_website/
├── app.py                 # Main Flask application
├── templates/             # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard_employer.html
│   ├── dashboard_candidate.html
│   ├── post_job.html
│   ├── job_detail.html
│   ├── apply.html
│   └── applications.html
├── static/
│   └── style.css          # Indeed-style CSS
├── uploads/               # Resume uploads
└── jobs.db                # SQLite database (auto-created)
```

## Key Routes
- `/` - Job listings + search
- `/register` - Sign up as employer or candidate
- `/login` - Sign in
- `/dashboard` - Role-based dashboard
- `/employer/post` - Post new job
- `/job/<id>` - Job details
- `/job/<id>/apply` - Apply form

## Deployment Notes
- Change `SECRET_KEY` in app.py for production
- Use PostgreSQL: set `SQLALCHEMY_DATABASE_URI`
- Serve with Gunicorn + Nginx
- Set `MAX_CONTENT_LENGTH` for uploads
- Add email verification for production

Built as a full working MVP - ready to customize and deploy.