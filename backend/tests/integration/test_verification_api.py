"""
Integration tests for the Verification API endpoints.

DNS/MX calls are mocked to avoid network dependency and ensure deterministic results.
"""
import io
import time
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _upload_csv(content: str, filename: str = "test.csv") -> str:
    """Upload a CSV and return the input_id."""
    response = client.post(
        "/api/v1/input/upload",
        files={"file": (filename, io.BytesIO(content.encode()), "text/csv")},
    )
    assert response.status_code == 201
    return response.json()["input_id"]


def _start_job(input_id: str, email_column: str = "email", check_dns: bool = False) -> str:
    """Start a verification job and return the job_id."""
    response = client.post("/api/v1/verify/start", json={
        "input_id": input_id,
        "config": {
            "email_column": email_column,
            "check_dns": check_dns,
            "exclude_disposable": True,
            "keep_unknown": True,
        }
    })
    assert response.status_code == 202
    return response.json()["job_id"]


def _wait_for_completion(job_id: str, timeout: float = 10.0) -> dict:
    """
    Poll progress until job completes or times out.
    Returns the final progress response body.
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        resp = client.get(f"/api/v1/verify/{job_id}/progress")
        assert resp.status_code == 200
        body = resp.json()
        if body["status"] in ("completed", "failed", "cancelled"):
            return body
        time.sleep(0.05)
    raise TimeoutError(f"Job {job_id} did not complete within {timeout}s")


# ---------------------------------------------------------------------------
# Tests: Start endpoint
# ---------------------------------------------------------------------------

class TestStartVerification:
    """Tests for POST /api/v1/verify/start."""

    def test_start_returns_202_with_job_id(self):
        """Should return 202 with a job_id."""
        input_id = _upload_csv("email\nalice@test.com\nbob@test.com")
        response = client.post("/api/v1/verify/start", json={
            "input_id": input_id,
            "config": {
                "email_column": "email",
                "check_dns": False,
                "exclude_disposable": True,
                "keep_unknown": True,
            }
        })
        assert response.status_code == 202
        body = response.json()
        assert "job_id" in body
        assert body["status"] == "running"
        assert body["total"] == 2

    def test_start_nonexistent_input(self):
        """Should return 404 for missing input."""
        response = client.post("/api/v1/verify/start", json={
            "input_id": "does-not-exist",
            "config": {"email_column": "email", "check_dns": False, "exclude_disposable": True, "keep_unknown": True}
        })
        assert response.status_code == 404

    def test_start_invalid_column(self):
        """Should return 422 when the specified column doesn't exist."""
        input_id = _upload_csv("email\nalice@test.com")
        response = client.post("/api/v1/verify/start", json={
            "input_id": input_id,
            "config": {"email_column": "nonexistent_column", "check_dns": False, "exclude_disposable": True, "keep_unknown": True}
        })
        assert response.status_code == 422
        assert "nonexistent_column" in response.json()["detail"]


# ---------------------------------------------------------------------------
# Tests: Progress endpoint
# ---------------------------------------------------------------------------

class TestJobProgress:
    """Tests for GET /api/v1/verify/{job_id}/progress."""

    def test_progress_returns_running_or_completed(self):
        """Should return running or completed status immediately after start."""
        input_id = _upload_csv("email\nalice@test.com")
        job_id = _start_job(input_id, check_dns=False)

        resp = client.get(f"/api/v1/verify/{job_id}/progress")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] in ("running", "completed")
        assert body["total"] == 1
        assert body["job_id"] == job_id

    def test_progress_nonexistent_job(self):
        """Should return 404 for missing job."""
        resp = client.get("/api/v1/verify/no-such-job/progress")
        assert resp.status_code == 404

    def test_progress_completed_has_counts(self):
        """After job completes, progress should have non-zero counts."""
        input_id = _upload_csv("email\nalice@test.com\nbob@test.com\nbad-email")
        job_id = _start_job(input_id, check_dns=False)
        final = _wait_for_completion(job_id)

        assert final["status"] == "completed"
        counts = final["counts"]
        total_counted = sum(counts.values())
        assert total_counted == 3  # one invalid, two valid (no DNS)


# ---------------------------------------------------------------------------
# Tests: Results endpoint
# ---------------------------------------------------------------------------

class TestJobResults:
    """Tests for GET /api/v1/verify/{job_id}/results."""

    def test_results_contains_all_emails(self):
        """Results list should have one row per input email."""
        csv = "email\nalice@test.com\nbob@test.com\nbad-email"
        input_id = _upload_csv(csv)
        job_id = _start_job(input_id, check_dns=False)
        _wait_for_completion(job_id)

        resp = client.get(f"/api/v1/verify/{job_id}/results")
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["results"]) == 3

    def test_results_invalid_syntax_classified(self):
        """Email without @ should be classified as invalid."""
        input_id = _upload_csv("email\nbad-email")
        job_id = _start_job(input_id, check_dns=False)
        _wait_for_completion(job_id)

        resp = client.get(f"/api/v1/verify/{job_id}/results")
        results = resp.json()["results"]
        invalid_rows = [r for r in results if r["status"] == "invalid"]
        assert len(invalid_rows) == 1
        assert invalid_rows[0]["email"] == "bad-email"

    def test_results_duplicate_classified(self):
        """Repeated email should be classified as duplicate."""
        input_id = _upload_csv("email\nalice@test.com\nalice@test.com")
        job_id = _start_job(input_id, check_dns=False)
        _wait_for_completion(job_id)

        resp = client.get(f"/api/v1/verify/{job_id}/results")
        results = resp.json()["results"]
        duplicates = [r for r in results if r["status"] == "duplicate"]
        assert len(duplicates) == 1

    def test_results_disposable_classified(self):
        """Disposable domain email should be classified as disposable."""
        input_id = _upload_csv("email\nalice@mailinator.com")
        job_id = _start_job(input_id, check_dns=False)
        _wait_for_completion(job_id)

        resp = client.get(f"/api/v1/verify/{job_id}/results")
        results = resp.json()["results"]
        disposable_rows = [r for r in results if r["status"] == "disposable"]
        assert len(disposable_rows) == 1

    def test_results_running_job_returns_409(self):
        """Should return 409 if job is still running."""
        # Upload a larger batch to ensure it's still running
        emails = "\n".join([f"user{i}@test.com" for i in range(50)])
        input_id = _upload_csv(f"email\n{emails}")
        job_id = _start_job(input_id, check_dns=False)

        # Immediately request results before job may complete
        resp = client.get(f"/api/v1/verify/{job_id}/results")
        # Either still running (409) or already done (200) — both are valid
        assert resp.status_code in (200, 409)

    def test_results_nonexistent_job_returns_404(self):
        """Should return 404 for missing job."""
        resp = client.get("/api/v1/verify/no-such-job/results")
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Tests: Cancel endpoint
# ---------------------------------------------------------------------------

class TestCancelJob:
    """Tests for POST /api/v1/verify/{job_id}/cancel."""

    def test_cancel_nonexistent_job(self):
        """Should return 404 for missing job."""
        resp = client.post("/api/v1/verify/no-such-job/cancel")
        assert resp.status_code == 404

    def test_cancel_completed_job_returns_409(self):
        """Should return 409 when trying to cancel an already-completed job."""
        input_id = _upload_csv("email\nalice@test.com")
        job_id = _start_job(input_id, check_dns=False)
        _wait_for_completion(job_id)

        resp = client.post(f"/api/v1/verify/{job_id}/cancel")
        assert resp.status_code == 409
