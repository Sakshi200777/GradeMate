# GradeMate — Smart Academic Assistant

> **A full-stack academic analytics, marks-based GPA tracking, What-If CGPA projection, and productivity web application built for university students.**

<!-- LIVE_DEMO_BANNER -->
🔗 **GitHub Repository:** [github.com/Sakshi200777/GradeMate](https://github.com/Sakshi200777/GradeMate)  
🌐 **Live Website (Vercel):** *Deployment in progress — will be updated immediately upon production launch*

---

## Live Demo

Once deployed on Vercel with persistent PostgreSQL (Neon), the public HTTPS production URL and health endpoint will be linked here alongside the repository homepage.

---

## Problem Statement & Objectives

University students often rely on scattered spreadsheets or inconsistent online calculators that assume uniform subject credits or introduce floating-point rounding drift. Many colleges—including Gurugram University programs—report **marks obtained** and **maximum marks** per subject rather than credit weights.

**GradeMate** solves this with:
1. **Marks-Based Precision Engine:** Uses Python `Decimal` arithmetic with exact `ROUND_HALF_UP` rounding for SGPA, CGPA, year-wise summaries, and percentages—completely independent of arbitrary or assumed subject credits.
2. **Longitudinal Academic Tracking:** Persists multi-semester subject mark sheets, detects backlogs/weak subjects, and computes semester-to-semester trajectories.
3. **Interactive What-If Target Planning:** Lets students save, edit, and simulate target CGPA goals backed by PostgreSQL persistence per user.
4. **Daily Study Consistency:** Combines an academic To-Do manager with a LeetCode-inspired daily activity heatmap calendar and customizable daily task goals.

---

## Key Features

- **Marks-Based GPA Calculator:** Dynamically compute semester percentage (`(Obtained / Max) × 100`) and SGPA (`(Obtained / Max) × 10`) across varying subject maximum marks and save directly to semester records.
- **Semester Records Management:** Create, edit, inspect, and delete semesters with passed/failed subject audit counts and unified multi-semester CGPA (`(Total Obtained / Total Max) × 10`).
- **Year-Wise CGPA Summary:** Automatically aggregates Year 1 (Sem 1–2) through Year 4 (Sem 7–8) plus custom semester combinations.
- **Academic Analytics & Charts:** Interactive Chart.js visualizations for SGPA/CGPA trajectories, marks percentage distribution, semester-over-semester deltas, and subject strength ranking.
- **What-If Academic Planner (Persistent):** Enter current marks, target CGPA, and upcoming maximum marks to compute Required Upcoming SGPA, Required Marks, and Feasibility Assessment (`Achievable`, `Already Achieved`, or `Not Achievable`), with persistent **Save Target** and **Edit Target** support.
- **To-Do List & LeetCode-Style Progress Calendar:** Manage categorized academic tasks with a custom daily target (`1–50` tasks/day), streak tracking, monthly completion calendar, and milestone progress.
- **Official-Style Printable Marksheets & CSV Exports:** Single-page A4 print-optimized marksheets (`@page` portrait CSS) and CSV transcript exports.
- **Student Profile & Security Controls:** Account isolation via Flask-Login, salted Werkzeug password hashing, CSRF protection (`Flask-WTF`), CSP security headers, global font-size accessibility settings, and PWA offline shell support.

---

## Technology Stack

- **Backend:** Python 3, Flask 3.1, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-Migrate
- **Frontend:** Jinja2 Templates, Modular CSS3 Design System (Dark Purple/Blue Glassmorphism), Vanilla JavaScript, Chart.js, Lucide Icons
- **Database:** PostgreSQL (Neon Serverless Postgres in production via `psycopg2-binary` / `pg8000` fallback), SQLite (local development)
- **Deployment & Hosting:** Vercel Serverless Python Runtime (`api/index.py` + `vercel.json`)
- **Testing & Linting:** Pytest (`93` automated tests), Ruff

---

## Project Architecture

```text
grademate/
├── api/
│   └── index.py                  # Vercel Serverless WSGI entry point
├── app/
│   ├── __init__.py               # Flask Application Factory & DB schema bootstrap
│   ├── config.py                 # Development, Testing, and Production configs
│   ├── extensions.py             # SQLAlchemy, Migrate, LoginManager, CSRFProtect
│   ├── forms/                    # WTForms login & registration validators
│   ├── models/                   # User, Semester, Subject, TodoTask, DailyTodoActivity, PlannerTarget
│   ├── routes/                   # Modular Blueprints (auth, dashboard, calculator, semesters, planner, todos, profile, reports, settings, landing)
│   ├── services/                 # Pure Python Decimal marks-based calculations & analytics
│   ├── static/                   # Design tokens, modular CSS, PWA assets, Chart/UI JS
│   ├── templates/                # Jinja2 HTML views & single-page A4 print templates
│   └── utils/                    # HTTP security headers & CSP helpers
├── docs/                         # Architecture, grading standards, setup & deployment docs
├── scripts/                      # PostgreSQL data migration & DB audit utilities
├── tests/                        # Comprehensive Pytest suite
├── requirements.txt              # Production dependencies
├── vercel.json                   # Vercel Python routing & function config
└── wsgi.py                       # Standard WSGI entry point
```

---

## Installation & Local Setup

### 1. Prerequisites
- Python 3.11+
- Git

### 2. Clone the Repository & Create a Virtual Environment
```bash
git clone https://github.com/Sakshi200777/GradeMate.git
cd GradeMate

# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy the safe template and customize values locally (never commit `.env`):
```bash
cp .env.example .env
```

Example `.env` variables:
```env
FLASK_ENV=development
FLASK_DEBUG=1
SECRET_KEY=replace-with-a-random-64-char-hex-secret
DATABASE_URL=sqlite:///grademate.db
SESSION_COOKIE_SECURE=False
```

### 5. Run Locally
```bash
python run.py
```
Open `http://127.0.0.1:5000` in your browser.

---

## Production Deployment (Vercel + PostgreSQL)

GradeMate deploys as a Flask serverless application on **Vercel** paired with persistent **Neon PostgreSQL**:
- `vercel.json` routes all incoming requests to `api/index.py` with `app/**` bundled.
- Production expects `FLASK_ENV=production`, a strong encrypted `SECRET_KEY`, `SESSION_COOKIE_SECURE=True`, and a persistent PostgreSQL connection string (`DATABASE_URL` or `STORAGE_DATABASE_URL`).
- Health & persistence verification is exposed at `/health`.

---

## Automated Testing

```bash
pytest -v
```

---

## License

Licensed under the MIT License — see [LICENSE](LICENSE).
