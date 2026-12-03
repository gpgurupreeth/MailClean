"""
Request body size limit middleware.

Rejects requests whose Content-Length exceeds MAX_REQUEST_BODY_MB before
reading the body, preventing memory exhaustion on oversized uploads.

The file-level validation in file_parser.py enforces the per-file limit;
this middleware is an earlier, coarser guard.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

# 11 MB hard ceiling — slightly above the 10 MB file limit to allow
# for multipart form overhead, but still reject clearly malicious payloads.
MAX_BODY_BYTES = 11 * 1024 * 1024


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                length = int(content_length)
                if length > MAX_BODY_BYTES:
                    return JSONResponse(
                        status_code=413,
                        content={
                            "detail": (
                                f"Request body too large "
                                f"({length / 1024 / 1024:.1f} MB). "
                                f"Maximum allowed is {MAX_BODY_BYTES // 1024 // 1024} MB."
                            )
                        },
                    )
            except ValueError:
                pass  # Malformed Content-Length — let the framework handle it

        return await call_next(request)
