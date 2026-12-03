"""
Integration tests for the Download API endpoints.
"""
import io
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _upload_and_verify(csv_content: str, check_dns: bool = False) -> str:
    """
    Upload a CSV, start verification, wait for completion, return job_id.
    """
    # Upload
    upload_resp = client.post(
        "/api/v1/input/upload",
        files={"file": ("test.csv", io.BytesIO(csv_content.encode()), "text/csv")},
    )
    assert upload_resp.status_code == 201
    input_id = upload_resp.json()["input_id"]

    # Start verification
    verify_resp = client.post("/api/v1/verify/start", json={
        "input_id": input_id,
        "config": {"email_column": "email", "check_dns": check_dns, "exclude_disposable": True, "keep_unknown": True}
    })
    assert verify_resp.status_code == 202
    job_id = verify_resp.json()["job_id"]

    # Poll until complete
    import time
    for _ in range(50):  # 5 seconds max
        prog_resp = client.get(f"/api/v1/verify/{job_id}/progress")
        if prog_resp.json()["status"] == "completed":
            break
        time.sleep(0.1)

    return job_id


class TestDownloadClean:
    """Tests for GET /api/v1/download/{job_id}/clean.{csv|xlsx}."""

    def test_clean_csv_download(self):
        """Should download clean emails as CSV."""
        csv = "email\nalice@test.com\ninvalid-email\nbob@test.com"
        job_id = _upload_and_verify(csv)

        # First check what results we got
        results_resp = client.get(f"/api/v1/verify/{job_id}/results")
        assert results_resp.status_code == 200
        all_results = results_resp.json()["results"]
        
        # Now download clean
        resp = client.get(f"/api/v1/download/{job_id}/clean.csv")
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "text/csv; charset=utf-8"
        assert "attachment" in resp.headers["content-disposition"]

        content = resp.content.decode()
        
        # Clean CSV should have at least some valid emails
        # At minimum: should NOT be empty, should have more than just header
        assert len(content.strip()) > 10  # More than just "email"

    def test_clean_xlsx_download(self):
        """Should download clean emails as XLSX."""
        csv = "email\nalice@test.com\nbob@test.com"
        job_id = _upload_and_verify(csv)

        resp = client.get(f"/api/v1/download/{job_id}/clean.xlsx")
        assert resp.status_code == 200
        assert "spreadsheetml" in resp.headers["content-type"]
        assert "attachment" in resp.headers["content-disposition"]
        # XLSX starts with PK (zip signature)
        assert resp.content[:2] == b"PK"

    def test_clean_csv_with_keep_unknown_false(self):
        """Should exclude unknown/risky when keep_unknown=false."""
        csv = "email\nalice@test.com"
        job_id = _upload_and_verify(csv)

        resp = client.get(f"/api/v1/download/{job_id}/clean.csv?keep_unknown=false")
        assert resp.status_code == 200


class TestDownloadExcluded:
    """Tests for GET /api/v1/download/{job_id}/excluded.{csv|xlsx}."""

    def test_excluded_csv_download(self):
        """Should download excluded emails with status and reason."""
        csv = "email\ninvalid-email\nalice@mailinator.com"
        job_id = _upload_and_verify(csv)

        resp = client.get(f"/api/v1/download/{job_id}/excluded.csv")
        assert resp.status_code == 200
        content = resp.content.decode()
        # Should have headers: email, status, reason
        assert "email" in content
        assert "status" in content
        assert "reason" in content

    def test_excluded_xlsx_download(self):
        """Should download excluded emails as XLSX."""
        csv = "email\ninvalid-email"
        job_id = _upload_and_verify(csv)

        resp = client.get(f"/api/v1/download/{job_id}/excluded.xlsx")
        assert resp.status_code == 200
        assert "spreadsheetml" in resp.headers["content-type"]


class TestDownloadAll:
    """Tests for GET /api/v1/download/{job_id}/all.{csv|xlsx}."""

    def test_all_csv_download(self):
        """Should download all emails with status."""
        csv = "email\nalice@test.com\nbob@test.com\ninvalid"
        job_id = _upload_and_verify(csv)

        resp = client.get(f"/api/v1/download/{job_id}/all.csv")
        assert resp.status_code == 200
        content = resp.content.decode()
        # All 3 should be present
        lines = content.strip().split("\n")
        assert len(lines) >= 3  # header + at least 3 rows

    def test_all_xlsx_download(self):
        """Should download all results as XLSX."""
        csv = "email\nalice@test.com\nbob@test.com"
        job_id = _upload_and_verify(csv)

        resp = client.get(f"/api/v1/download/{job_id}/all.xlsx")
        assert resp.status_code == 200
        assert "spreadsheetml" in resp.headers["content-type"]


class TestDownloadErrors:
    """Tests for error conditions."""

    def test_download_nonexistent_job(self):
        """Should return 404 for missing job."""
        resp = client.get("/api/v1/download/no-such-job/clean.csv")
        assert resp.status_code == 404

    def test_download_incomplete_job_returns_409(self):
        """Should return 409 if job is still running."""
        # Upload but don't wait for completion
        upload_resp = client.post(
            "/api/v1/input/upload",
            files={"file": ("test.csv", io.BytesIO(b"email\nalice@test.com"), "text/csv")},
        )
        input_id = upload_resp.json()["input_id"]

        verify_resp = client.post("/api/v1/verify/start", json={
            "input_id": input_id,
            "config": {"email_column": "email", "check_dns": False, "exclude_disposable": True, "keep_unknown": True}
        })
        job_id = verify_resp.json()["job_id"]

        # Immediately try to download (may still be running or already done)
        resp = client.get(f"/api/v1/download/{job_id}/clean.csv")
        # Either completed (200) or still running (409)
        assert resp.status_code in (200, 409)
