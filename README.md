# GradeMate — Smart Academic Assistant

GradeMate is a modern, production-oriented academic management web application for college and university students. It empowers students to calculate grades with exact precision, maintain longitudinal academic records across semesters, analyze academic progress, and plan future semesters using mathematical feasibility modeling.

Unlike basic GPA calculators, GradeMate is built on clean full-stack architectural principles: an Application Factory pattern in Flask, decoupled Python calculation services using Decimal arithmetic, a modular CSS design system, and strict user data privacy.

---

## Key Features

- **Exact Decimal Calculation Engine:** Zero floating-point rounding errors on credit-weighted SGPA and CGPA.
- **Configurable Grading Schemes:** Out-of-the-box support for the Indian UGC 10-point CBCS scale, US 4.0 scale, and custom institution schemas.
- **Academic Dashboard:** Clean visualizations of cumulative GPA, completed credits, and historical trends.
- **Interactive Semester Management:** Add, edit, review, and delete semesters and course subjects with dynamic client and authoritative server calculation.
- **What-If Academic Planner:** Determine the exact future SGPA needed to achieve target CGPA goals with feasibility warnings.
- **Student Privacy & Isolation:** Every student's records are strictly isolated; cross-user access is impossible.
- **Reports & Academic Summaries:** Export semester summaries to CSV and generate printable reports with clear unofficial disclaimers.

---

## Technology Stack

- **Backend:** Python 3, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-Migrate
- **Frontend:** HTML5, CSS3 Custom Properties Design System, Vanilla JavaScript (ES modules), Chart.js, Lucide Icons
- **Database:** SQLite (local development), PostgreSQL (production)
- **Code Quality & Testing:** Pytest, Ruff linter/formatter

---

## Project Structure

```text
grademate/
├── app/
│   ├── __init__.py           # Flask Application Factory (create_app)
│   ├── config.py             # Environment configurations (Dev, Test, Prod)
│   ├── extensions.py         # SQLAlchemy, Migrate, LoginManager, CSRF
│   ├── forms/                # Form validation classes
│   ├── models/               # SQLAlchemy ORM models
│   ├── routes/               # Modular Flask Blueprints
│   ├── services/             # Pure Python business and calculation logic
│   ├── static/               # Design system tokens, CSS, JS modules, SVGs
│   ├── templates/            # Jinja2 HTML templates
│   └── utils/                # Security headers and validator helpers
├── docs/                     # Architecture, grading rules, setup & deployment
├── tests/                    # Automated pytest suite
├── run.py                    # Local development runner
├── wsgi.py                   # Production WSGI entry point
├── requirements.txt          # Pinned Python dependencies
└── pyproject.toml            # Project configuration and Ruff settings
```

---

## Local Setup & Quickstart

### 1. Prerequisites
- Python 3.11 or higher
- Git

### 2. Setup Virtual Environment
```powershell
# Windows
cd grademate
py -m venv .venv
.\.venv\Scripts\Activate.ps1

# macOS / Linux
cd grademate
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment
```bash
cp .env.example .env
```

### 5. Run the Local Development Server
```bash
python run.py
```
Open your browser at `http://127.0.0.1:5000`.

---

## Testing & Quality Assurance

Run the automated test suite:
```bash
pytest
```

Run code formatting and linting checks:
```bash
ruff check .
```

---

## Development Roadmap & Status

- [x] **Milestone 1:** Requirements, architecture, design tokens, and project setup.
- [ ] **Milestone 2:** Responsive landing page and complete dashboard design with correct empty states.
- [ ] **Milestone 3:** Python calculation engine with automated tests.
- [ ] **Milestone 4:** Database models, migrations, and semester management.
- [ ] **Milestone 5:** Authentication, authorization, and security controls.
- [ ] **Milestone 6:** Dashboard integration, charts, and academic analytics.
- [ ] **Milestone 7:** Academic planner and reports.
- [ ] **Milestone 8:** Responsive QA, accessibility, security checks, deployment, and documentation.

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
