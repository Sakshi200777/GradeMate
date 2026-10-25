# GradeMate Production Deployment Guide

## 1. Production Architecture

In production, GradeMate runs behind a reverse proxy (such as Nginx, Caddy, or Cloudflare) with a production-grade WSGI HTTP server:

```
[ Internet / Browser ]
          │ (HTTPS : 443)
          ▼
[ Nginx / Cloudflare (SSL Termination & Static Asset Caching) ]
          │ (Reverse Proxy HTTP : 8000)
          ▼
[ Gunicorn / Waitress (WSGI Server running wsgi.py) ]
          │
          ▼
[ GradeMate Flask Application ]
          │
          ▼
[ Managed PostgreSQL Database (SSL required) ]
```

---

## 2. Environment Variables Checklist

Set these environment variables on your production server or hosting platform (e.g. Render, Railway, Fly.io, AWS, Heroku):

| Variable | Description | Example Production Value |
|---|---|---|
| `FLASK_ENV` | Environment identifier | `production` |
| `FLASK_DEBUG` | Enable/disable debug mode | `0` (CRITICAL: Must be 0) |
| `SECRET_KEY` | High-entropy random key for session encryption | 64+ char random string (`openssl rand -hex 32`) |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@host:5432/grademate_db?sslmode=require` |
| `SESSION_COOKIE_SECURE` | Enforce HTTPS-only cookies | `True` |
| `SESSION_COOKIE_HTTPONLY` | Block JavaScript cookie access | `True` |
| `SESSION_COOKIE_SAMESITE` | CSRF cookie defense | `Lax` or `Strict` |

---

## 3. Database Migrations in Production

Never use raw `db.create_all()` in production. Always execute Alembic migrations:

```bash
flask db upgrade
```

---

## 4. Running with Gunicorn (Linux Production)

Install `gunicorn` and `psycopg2-binary`:
```bash
pip install gunicorn psycopg2-binary
```

Start the WSGI server:
```bash
gunicorn --workers 4 --threads 2 --bind 0.0.0.0:8000 "wsgi:app"
```

For Windows production environments, use `waitress`:
```bash
pip install waitress
waitress-serve --port=8000 wsgi:app
```

---

## 5. Security Checklist
- [x] HTTPS enforced via reverse proxy or SSL certificates (Let's Encrypt).
- [x] Debug mode strictly disabled (`FLASK_DEBUG=0`).
- [x] Strong random `SECRET_KEY` stored in server environment, never committed to git.
- [x] CSRF protection enabled on all state-changing forms.
- [x] Content Security Policy (CSP) and HTTP security headers configured.
- [x] Database credentials restricted with principle of least privilege.
- [x] Regular automated PostgreSQL backups (`pg_dump`).
