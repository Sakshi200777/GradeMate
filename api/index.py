"""
Vercel Serverless Function Entry Point for GradeMate.
Exposes the WSGI application callable for Vercel's Python runtime.
"""

import os
import sys
from pathlib import Path

# Add project root directory to sys.path so 'app' imports correctly
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from app import create_app

# Instantiate Flask application in production mode
app = create_app(os.getenv("FLASK_ENV", "production"))
