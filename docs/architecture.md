# GradeMate System Architecture

## 1. Overview and High-Level Architecture

GradeMate is a modern, modular Flask-based academic management platform designed specifically for college and university students. The architecture prioritizes separation of concerns, strict user data isolation, deterministic mathematical calculations, and maintainable, beginner-friendly software patterns.

```
+-----------------------------------------------------------------------+
|                             Client Tier                               |
|        Semantic HTML5 + Modular CSS Design System + Vanilla JS        |
|                  Responsive Layouts (Desktop & Mobile)                |
+-----------------------------------^-----------------------------------+
                                    | HTTP / HTTPS / Form Post / JSON API
+-----------------------------------v-----------------------------------+
|                        Presentation Tier (Flask)                      |
|  - Application Factory (`create_app`)                                  |
|  - Blueprints: auth, dashboard, calculator, semesters, analytics,     |
|    planner, reports, settings                                         |
|  - Jinja2 Template Engine (SSR)                                       |
|  - CSRF Protection (Flask-WTF) & Security Headers                     |
+-----------------------------------^-----------------------------------+
                                    | Python Function Calls / DTOs
+-----------------------------------v-----------------------------------+
|                           Business Logic Tier                         |
|  - GPA Calculation Engine (`gpa_service.py` with Decimal precision)   |
|  - Grading Scheme Rules & Normalization (`grading_service.py`)        |
|  - Analytics & Trend Service (`analytics_service.py`)                 |
|  - What-If & Feasibility Planner (`planner_service.py`)               |
|  - Academic Report Generator (`export_service.py`)                    |
+-----------------------------------^-----------------------------------+
                                    | ORM Queries / Unit of Work
+-----------------------------------v-----------------------------------+
|                            Persistence Tier                           |
|  - SQLAlchemy 2.0 ORM Models: User, Semester, Subject, GradingScheme   |
|  - Alembic / Flask-Migrate database migrations                        |
|  - Local: SQLite | Production: PostgreSQL                             |
+-----------------------------------------------------------------------+
```

---

## 2. Request Lifecycle and Data Flow

A request travels through the following well-defined layers:

1. **Client / Browser:**
   - The user triggers an action (e.g., submits a semester form or requests a live GPA calculation).
   - In live mode (e.g., GPA calculator interactive preview), Vanilla JavaScript gathers input values and sends an asynchronous request to the server, or computes an instant client-side preview using matching logic.
   - For state mutations (saving semesters, logging in), a standard HTML form POST with a CSRF token is submitted.

2. **Security & Middleware:**
   - Flask validates the CSRF token on mutating requests (POST, PUT, DELETE).
   - Session cookies are decrypted and validated.
   - Security headers (CSP, X-Frame-Options, X-Content-Type-Options) are added to all outgoing responses.

3. **Routing (Blueprints):**
   - The route handler inspects request parameters or form data.
   - For protected routes, `current_user` is verified via `Flask-Login` (`@login_required`).
   - Every database query enforces user ownership (e.g., `Semester.query.filter_by(id=semester_id, user_id=current_user.id)`).

4. **Service Layer (Pure Python Services):**
   - Routes **never** execute raw math or complex analytics queries directly.
   - Instead, routes invoke dedicated service functions (e.g., `calculate_sgpa(subjects, scheme)`).
   - Services operate on standard Python data structures or models and use Python's `Decimal` type to avoid floating point imprecision.

5. **Data Access (SQLAlchemy ORM):**
   - Models define schemas, relationships, cascade deletes, and constraints.
   - Operations occur within managed database transactions (`db.session.commit()`).

6. **Response Rendering:**
   - Jinja2 templates render HTML with contextual data, toast notifications, and accessible form error states.
   - JSON endpoints return structured data with appropriate HTTP status codes (200, 400, 403, 404, 500).

---

## 3. Directory Layout and Responsibilities

- **`app/`**: Core application package.
  - **`config.py`**: Configuration classes (`BaseConfig`, `DevelopmentConfig`, `TestingConfig`, `ProductionConfig`).
  - **`extensions.py`**: Instantiates Flask extensions without binding them to an app instance (`db`, `migrate`, `login_manager`, `csrf`).
  - **`models/`**: SQLAlchemy models (`User`, `Semester`, `Subject`, `GradingScheme`).
  - **`routes/`**: Blueprints separating logical domains (`auth`, `dashboard`, `semesters`, etc.).
  - **`services/`**: Pure Python business logic and calculation routines.
  - **`forms/`**: Flask-WTF form classes with server-side validators.
  - **`utils/`**: Helper utilities (security headers, formatting, custom validators).
  - **`templates/`**: Server-rendered Jinja2 HTML templates.
  - **`static/`**: Static assets including modular CSS design tokens, Vanilla JS modules, and SVGs.
- **`tests/`**: Automated test suite (unit tests for services, integration tests for routes and auth).
- **`docs/`**: Technical guides for architecture, grading rules, setup, and deployment.
- **`run.py`**: Local development entry point.
- **`wsgi.py`**: Production WSGI entry point (for Gunicorn/Waitress).

---

## 4. Multi-Tenant User Isolation Model

To guarantee student privacy:
- Every academic model (`Semester`, `Subject`) possesses a mandatory foreign key to `User.id`.
- The subject records are either directly tied to a user or scoped strictly within a semester owned by the user.
- Route parameters (such as `/semesters/<int:semester_id>`) perform mandatory verification that `semester.user_id == current_user.id`. If not matching, a `404 Not Found` or `403 Forbidden` response is immediately returned.
- Testing explicitly verifies cross-user access attempts to prevent data leakage.
