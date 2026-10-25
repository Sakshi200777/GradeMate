# GradeMate Local Setup & Developer Guide

Welcome to GradeMate! This guide provides step-by-step instructions for running, developing, and testing GradeMate locally on Windows, macOS, or Linux.

---

## 1. Prerequisites

- **Python 3.11+** installed (GradeMate is verified on Python 3.11, 3.12, 3.13, and 3.14).
- **Git** version control.
- Any modern web browser (Chrome, Firefox, Safari, Edge).

---

## 2. Quickstart Installation

### Step 1: Open Terminal / PowerShell and Navigate to Project
```powershell
# On Windows
cd C:\Users\zzkumpa\grademate

# On macOS / Linux
cd /path/to/grademate
```

### Step 2: Create and Activate Virtual Environment
```powershell
# Windows
py -m venv .venv
.\.venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Copy the example environment file:
```powershell
# Windows
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```
For local development, the default SQLite settings in `.env` are ready to use out of the box.

### Step 5: Run the Development Server
```bash
python run.py
```
Open your browser and navigate to:
**`http://127.0.0.1:5000`**

---

## 3. Running Automated Tests & Linting

GradeMate includes a comprehensive pytest suite and Ruff linter.

### Run All Tests:
```bash
pytest
```

### Run Ruff Code Quality Linter:
```bash
ruff check .
```

### Format Code with Ruff:
```bash
ruff format .
```

---

## 4. Beginner Developer Tips

- **What is an Application Factory?**
  In `app/__init__.py`, the `create_app()` function creates and configures the Flask instance. This allows us to create separate instances for production, development, and testing with isolated databases and settings.
- **What is a Blueprint?**
  Instead of putting all routes in a single giant file, Blueprints (`app/routes/`) group related endpoints together (e.g. `auth.py`, `calculator.py`, `semesters.py`).
- **Where are calculations done?**
  Calculation logic lives inside `app/services/gpa_service.py`. This ensures formulas are independent from templates or web routes and can be 100% unit tested without spinning up web browsers.
