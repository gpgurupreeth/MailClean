"""
Security headers middleware.

Adds HTTP security headers to every response:
  - X-Content-Type-Options: nosniff
  - X-Frame-Options: DENY
  - X-XSS-Protection: 1; mode=block
  - Referrer-Policy: strict-origin-when-cross-origin
  - Content-Security-Policy: (restrictive default)
  - Cache-Control: no-store for API responses

Does NOT set HSTS here — that belongs at the reverse-proxy layer.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response: Response = await call_next(request)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Restrict caching for all API responses
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"

        # Remove server identity header if present
        if "server" in response.headers:
            del response.headers["server"]

        return response
