"""
Security utility module for HTTP headers and response protection.
"""

from flask import Response


def apply_security_headers(response: Response) -> Response:
    """
    Applies standard industry security headers to every HTTP response.
    Protects against clickjacking, MIME sniffing, and cross-site scripting.
    """
    # Prevent browsers from MIME-sniffing the response away from declared content-type
    response.headers["X-Content-Type-Options"] = "nosniff"

    # Prevent clickjacking by forbidding embedding in iframes
    response.headers["X-Frame-Options"] = "DENY"

    # Enable XSS filtering in browsers that support it
    response.headers["X-XSS-Protection"] = "1; mode=block"

    # Referrer policy to prevent sensitive URI leakage
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

    # Permissions-Policy to disable unnecessary browser hardware capabilities
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

    # Content-Security-Policy (Allow local styles/scripts and Chart.js CDN / Lucide CDN if used)
    # Using 'unsafe-inline' for simple style/scripts during initial stages while keeping script sources restricted
    csp = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com data:; "
        "img-src 'self' data:; "
        "manifest-src 'self'; "
        "worker-src 'self'; "
        "connect-src 'self';"
    )
    response.headers["Content-Security-Policy"] = csp

    return response
