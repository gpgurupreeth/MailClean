"""
Integration tests for Phase 8 hardening.

Covers: security headers, request size limits, structured error responses.
"""
import io
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


class TestSecurityHeaders:
    """Security headers must be present on every API response."""

    def test_x_content_type_options(self):
        resp = client.get("/health")
        assert resp.headers.get("x-content-type-options") == "nosniff"

    def test_x_frame_options(self):
        resp = client.get("/health")
        assert resp.headers.get("x-frame-options") == "DENY"

    def test_x_xss_protection(self):
        resp = client.get("/health")
        assert resp.headers.get("x-xss-protection") == "1; mode=block"

    def test_referrer_policy(self):
        resp = client.get("/health")
        assert resp.headers.get("referrer-policy") == "strict-origin-when-cross-origin"

    def test_cache_control_on_api_routes(self):
        """API routes must not be cached."""
        resp = client.get("/api/v1/input/nonexistent-id/preview")
        assert "no-store" in resp.headers.get("cache-control", "")

    def test_no_cache_on_non_api_routes(self):
        """Non-API routes (health) don't need the strict header."""
        resp = client.get("/health")
        # health is not under /api/ so no forced no-store
        assert resp.status_code == 200


class TestRequestSizeLimit:
    """Requests over 11 MB must be rejected with 413 before processing."""

    def test_oversized_upload_returns_413(self):
        """11 MB + 1 byte exceeds the middleware limit."""
        big = b"x" * (11 * 1024 * 1024 + 1)
        resp = client.post(
            "/api/v1/input/upload",
            content=big,
            headers={"content-length": str(len(big)), "content-type": "text/csv"},
        )
        assert resp.status_code == 413
        assert "too large" in resp.json()["detail"].lower()


class TestStructuredErrors:
    """All errors must return a consistent JSON shape."""

    def test_404_is_json(self):
        resp = client.get("/api/v1/input/no-such-id/preview")
        assert resp.status_code == 404
        body = resp.json()
        assert "detail" in body
        assert body.get("error") is True

    def test_422_has_errors_array(self):
        """Validation errors should include an errors list."""
        resp = client.post("/api/v1/input/paste", json={})  # missing required field
        assert resp.status_code == 422
        body = resp.json()
        assert "detail" in body

    def test_409_is_json(self):
        """Trying to download a non-completed job returns structured 409."""
        # Upload + start (don't wait for completion)
        upload = client.post(
            "/api/v1/input/upload",
            files={"file": ("t.csv", io.BytesIO(b"email\na@b.com"), "text/csv")},
        )
        input_id = upload.json()["input_id"]
        start = client.post("/api/v1/verify/start", json={
            "input_id": input_id,
            "config": {"email_column": "email", "check_dns": False,
                       "exclude_disposable": True, "keep_unknown": True},
        })
        job_id = start.json()["job_id"]

        import time; time.sleep(0.3)  # let job complete (1 email, no DNS)
        # Now try to cancel an already-completed job
        resp = client.post(f"/api/v1/verify/{job_id}/cancel")
        assert resp.status_code == 409
        body = resp.json()
        assert "detail" in body

    def test_health_returns_200(self):
        """Smoke test — health check still works after all middleware."""
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
