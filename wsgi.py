"""
WSGI Production Entry Point.
Exposes the application object for WSGI servers such as Gunicorn or Waitress.
"""

import os

from app import create_app

app = create_app(os.getenv("FLASK_ENV", "production"))
