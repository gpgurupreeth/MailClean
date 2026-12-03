"""
Integration tests for the Input API endpoints.
"""
import io
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def make_csv_bytes(content: str) -> bytes:
    return content.encode("utf-8")


def upload_csv(content: str, filename: str = "test.csv"):
    """Helper to POST a CSV upload."""
    return client.post(
        "/api/v1/input/upload",
        files={"file": (filename, io.BytesIO(make_csv_bytes(content)), "text/csv")},
    )


class TestUploadEndpoint:
    """Tests for POST /api/v1/input/upload."""

    def test_upload_valid_csv(self):
        """Should accept a valid CSV and return 201 with input_id."""
        response = upload_csv("email,name\nalice@test.com,Alice\nbob@test.com,Bob")
        assert response.status_code == 201
        body = response.json()
        assert "input_id" in body
        assert body["total_rows"] == 2
        assert body["filename"] == "test.csv"
        assert "email" in body["detected_columns"]
        assert body["suggested_email_column"] == "email"

    def test_upload_csv_no_headers(self):
        """Should handle CSV without headers."""
        response = upload_csv(
            "alice@test.com\nbob@test.com\ncarol@test.org",
            filename="emails_only.csv",
        )
        assert response.status_code == 201
        body = response.json()
        assert body["total_rows"] >= 2

    def test_upload_csv_blank_rows(self):
        """Blank rows are preserved — they are real records (counted as invalid in verification)."""
        response = upload_csv("email\nalice@test.com\n\n\nbob@test.com")
        assert response.status_code == 201
        body = response.json()
        # 4 data rows: alice, blank, blank, bob
        assert body["total_rows"] == 4

    def test_upload_unsupported_extension(self):
        """Should reject non-CSV, non-XLSX files."""
        response = client.post(
            "/api/v1/input/upload",
            files={"file": ("report.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
        )
        assert response.status_code == 422
        assert "Unsupported" in response.json()["detail"]

    def test_upload_empty_csv(self):
        """Should return 422 for empty CSV."""
        response = upload_csv("")
        assert response.status_code == 422

    def test_upload_returns_suggested_column(self):
        """Should auto-detect email column."""
        response = upload_csv("user_id,contact_email,phone\n1,alice@test.com,555-0001")
        assert response.status_code == 201
        body = response.json()
        assert body["suggested_email_column"] == "contact_email"

    def test_upload_with_explicit_column_override(self):
        """Should respect manually specified email_column."""
        response = client.post(
            "/api/v1/input/upload",
            files={"file": ("test.csv", io.BytesIO(b"col_a,col_b\nalice@test.com,bob@test.com"), "text/csv")},
            data={"email_column": "col_b"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["suggested_email_column"] == "col_b"


class TestPasteEndpoint:
    """Tests for POST /api/v1/input/paste."""

    def test_paste_newline_separated_emails(self):
        """Should parse newline-separated emails."""
        response = client.post(
            "/api/v1/input/paste",
            json={"content": "alice@test.com\nbob@test.com\ncarol@test.org"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["total_emails"] == 3
        assert "alice@test.com" in body["preview_emails"]
        assert "input_id" in body

    def test_paste_comma_separated_emails(self):
        """Should parse comma-separated emails."""
        response = client.post(
            "/api/v1/input/paste",
            json={"content": "a@test.com, b@test.com, c@test.com"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["total_emails"] == 3

    def test_paste_deduplicates_emails(self):
        """Should deduplicate emails in the response."""
        response = client.post(
            "/api/v1/input/paste",
            json={"content": "alice@test.com\nALICE@TEST.COM\nalice@test.com"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["total_emails"] == 1

    def test_paste_empty_content(self):
        """Should return 422 for empty content."""
        response = client.post(
            "/api/v1/input/paste",
            json={"content": "   "},
        )
        assert response.status_code == 422

    def test_paste_missing_content_field(self):
        """Should return 422 when content field is missing."""
        response = client.post("/api/v1/input/paste", json={})
        assert response.status_code == 422

    def test_paste_preview_capped_at_10(self):
        """Preview should contain at most 10 emails."""
        emails = [f"user{i}@test.com" for i in range(20)]
        response = client.post(
            "/api/v1/input/paste",
            json={"content": "\n".join(emails)},
        )
        assert response.status_code == 201
        body = response.json()
        assert len(body["preview_emails"]) == 10
        assert body["total_emails"] == 20


class TestPreviewEndpoint:
    """Tests for GET /api/v1/input/{id}/preview."""

    def _create_input(self) -> str:
        """Create a test input and return its input_id."""
        response = upload_csv("email,name\nalice@test.com,Alice\nbob@test.com,Bob")
        assert response.status_code == 201
        return response.json()["input_id"]

    def test_preview_returns_metadata(self):
        """Should return structured metadata."""
        input_id = self._create_input()
        response = client.get(f"/api/v1/input/{input_id}/preview")
        assert response.status_code == 200
        body = response.json()
        assert body["metadata"]["input_id"] == input_id
        assert body["metadata"]["total_rows"] == 2
        assert body["metadata"]["source_type"] == "file"
        assert body["metadata"]["suggested_email_column"] == "email"

    def test_preview_returns_rows(self):
        """Should return preview rows with correct email field."""
        input_id = self._create_input()
        response = client.get(f"/api/v1/input/{input_id}/preview")
        assert response.status_code == 200
        body = response.json()
        assert len(body["preview_rows"]) == 2
        assert body["preview_rows"][0]["email"] == "alice@test.com"
        assert body["preview_rows"][0]["row_number"] == 1

    def test_preview_returns_column_info(self):
        """Should include column info with is_email_column flag."""
        input_id = self._create_input()
        response = client.get(f"/api/v1/input/{input_id}/preview")
        assert response.status_code == 200
        body = response.json()
        cols = {c["name"]: c for c in body["metadata"]["detected_columns"]}
        assert cols["email"]["is_email_column"] is True
        assert cols["name"]["is_email_column"] is False

    def test_preview_not_found(self):
        """Should return 404 for non-existent input_id."""
        response = client.get("/api/v1/input/nonexistent-id/preview")
        assert response.status_code == 404

    def test_preview_pasted_input(self):
        """Should return preview for pasted email input."""
        paste_resp = client.post(
            "/api/v1/input/paste",
            json={"content": "alice@test.com\nbob@test.com"},
        )
        input_id = paste_resp.json()["input_id"]
        response = client.get(f"/api/v1/input/{input_id}/preview")
        assert response.status_code == 200
        body = response.json()
        assert body["metadata"]["source_type"] == "paste"
        assert len(body["preview_rows"]) == 2


class TestDeleteEndpoint:
    """Tests for DELETE /api/v1/input/{id}."""

    def test_delete_existing_input(self):
        """Should delete an existing input and return 204."""
        response = upload_csv("email\nalice@test.com")
        input_id = response.json()["input_id"]

        del_response = client.delete(f"/api/v1/input/{input_id}")
        assert del_response.status_code == 204

        # Should be gone now
        preview = client.get(f"/api/v1/input/{input_id}/preview")
        assert preview.status_code == 404

    def test_delete_nonexistent_input(self):
        """Should return 404 for non-existent input."""
        response = client.delete("/api/v1/input/does-not-exist")
        assert response.status_code == 404
