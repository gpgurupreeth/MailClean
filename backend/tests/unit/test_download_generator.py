"""
Unit tests for download_generator.py
"""
import io
import pytest
import pandas as pd
from app.services.download_generator import (
    generate_clean_csv,
    generate_excluded_csv,
    generate_all_csv,
    generate_clean_xlsx,
    generate_excluded_xlsx,
    generate_all_xlsx,
)

SAMPLE_RESULTS = [
    {"email": "alice@test.com",    "status": "valid",      "reason": "All checks passed", "row_number": 1},
    {"email": "bob@test.com",      "status": "valid",      "reason": "All checks passed", "row_number": 2},
    {"email": "bad-email",         "status": "invalid",    "reason": "Bad syntax",        "row_number": 3},
    {"email": "dupe@test.com",     "status": "duplicate",  "reason": "Duplicate",         "row_number": 4},
    {"email": "dupe@test.com",     "status": "duplicate",  "reason": "Duplicate",         "row_number": 5},
    {"email": "temp@mailinator.com","status": "disposable","reason": "Disposable domain", "row_number": 6},
    {"email": "maybe@unknown.xyz", "status": "unknown",    "reason": "DNS timeout",       "row_number": 7},
    {"email": "risky@catchall.io", "status": "risky",      "reason": "Catch-all detected","row_number": 8},
]


class TestGenerateCleanCSV:
    def test_includes_valid_emails(self):
        content = generate_clean_csv(SAMPLE_RESULTS).decode()
        assert "alice@test.com" in content
        assert "bob@test.com" in content

    def test_excludes_invalid(self):
        content = generate_clean_csv(SAMPLE_RESULTS).decode()
        assert "bad-email" not in content

    def test_excludes_duplicates(self):
        content = generate_clean_csv(SAMPLE_RESULTS).decode()
        assert "dupe@test.com" not in content

    def test_excludes_disposable(self):
        content = generate_clean_csv(SAMPLE_RESULTS).decode()
        assert "mailinator.com" not in content

    def test_includes_unknown_when_keep_true(self):
        content = generate_clean_csv(SAMPLE_RESULTS, keep_unknown=True).decode()
        assert "maybe@unknown.xyz" in content
        assert "risky@catchall.io" in content

    def test_excludes_unknown_when_keep_false(self):
        content = generate_clean_csv(SAMPLE_RESULTS, keep_unknown=False).decode()
        assert "maybe@unknown.xyz" not in content
        assert "risky@catchall.io" not in content

    def test_only_email_column(self):
        content = generate_clean_csv(SAMPLE_RESULTS).decode()
        # Should NOT contain status or reason columns
        lines = content.strip().split("\n")
        assert lines[0].strip() == "email"  # header (strip to handle CRLF)

    def test_returns_bytes(self):
        result = generate_clean_csv(SAMPLE_RESULTS)
        assert isinstance(result, bytes)

    def test_empty_results(self):
        result = generate_clean_csv([])
        assert isinstance(result, bytes)
        # Should produce a valid (empty) CSV
        df = pd.read_csv(io.StringIO(result.decode()))
        assert len(df) == 0


class TestGenerateExcludedCSV:
    def test_includes_invalid(self):
        content = generate_excluded_csv(SAMPLE_RESULTS).decode()
        assert "bad-email" in content

    def test_includes_duplicates(self):
        content = generate_excluded_csv(SAMPLE_RESULTS).decode()
        assert "dupe@test.com" in content

    def test_includes_disposable(self):
        content = generate_excluded_csv(SAMPLE_RESULTS).decode()
        assert "mailinator.com" in content

    def test_excludes_valid(self):
        content = generate_excluded_csv(SAMPLE_RESULTS).decode()
        assert "alice@test.com" not in content
        assert "bob@test.com" not in content

    def test_has_status_and_reason_columns(self):
        content = generate_excluded_csv(SAMPLE_RESULTS).decode()
        assert "status" in content
        assert "reason" in content

    def test_excludes_unknown_by_default(self):
        """With keep_unknown=True (default), unknown/risky stay in clean — not excluded."""
        content = generate_excluded_csv(SAMPLE_RESULTS, keep_unknown=True).decode()
        assert "maybe@unknown.xyz" not in content
        assert "risky@catchall.io" not in content

    def test_includes_unknown_when_keep_false(self):
        """With keep_unknown=False, unknown/risky go to excluded."""
        content = generate_excluded_csv(SAMPLE_RESULTS, keep_unknown=False).decode()
        assert "maybe@unknown.xyz" in content
        assert "risky@catchall.io" in content


class TestGenerateAllCSV:
    def test_includes_all_emails(self):
        content = generate_all_csv(SAMPLE_RESULTS).decode()
        for r in SAMPLE_RESULTS:
            assert r["email"] in content

    def test_has_all_columns(self):
        content = generate_all_csv(SAMPLE_RESULTS).decode()
        assert "email" in content
        assert "status" in content
        assert "reason" in content


class TestGenerateCleanXLSX:
    def test_returns_valid_xlsx_bytes(self):
        result = generate_clean_xlsx(SAMPLE_RESULTS)
        assert isinstance(result, bytes)
        assert result[:2] == b"PK"  # XLSX is a ZIP file

    def test_readable_by_pandas(self):
        result = generate_clean_xlsx(SAMPLE_RESULTS)
        df = pd.read_excel(io.BytesIO(result))
        assert "email" in df.columns

    def test_contains_valid_emails(self):
        result = generate_clean_xlsx(SAMPLE_RESULTS)
        df = pd.read_excel(io.BytesIO(result))
        assert "alice@test.com" in df["email"].values

    def test_excludes_invalid(self):
        result = generate_clean_xlsx(SAMPLE_RESULTS)
        df = pd.read_excel(io.BytesIO(result))
        assert "bad-email" not in df["email"].values


class TestGenerateExcludedXLSX:
    def test_returns_valid_xlsx_bytes(self):
        result = generate_excluded_xlsx(SAMPLE_RESULTS)
        assert result[:2] == b"PK"

    def test_contains_invalid_emails(self):
        result = generate_excluded_xlsx(SAMPLE_RESULTS)
        df = pd.read_excel(io.BytesIO(result))
        assert "bad-email" in df["email"].values


class TestGenerateAllXLSX:
    def test_contains_all_rows(self):
        result = generate_all_xlsx(SAMPLE_RESULTS)
        df = pd.read_excel(io.BytesIO(result))
        assert len(df) == len(SAMPLE_RESULTS)
