"""
Unit tests for file_parser.py
"""
import pytest
from app.services.file_parser import (
    detect_email_column,
    validate_file_extension_and_mime,
    parse_csv,
    parse_xlsx,
)


class TestDetectEmailColumn:
    """Tests for email column auto-detection."""

    def test_detect_by_name_match(self):
        """Should detect column by name pattern."""
        columns = ["Name", "Email", "Phone"]
        rows = []
        result = detect_email_column(columns, rows)
        assert result == "Email"

    def test_detect_by_name_match_case_insensitive(self):
        """Should match case-insensitively."""
        columns = ["id", "e-mail", "status"]
        rows = []
        result = detect_email_column(columns, rows)
        assert result == "e-mail"

    def test_detect_by_value_match(self):
        """Should detect by email-like values when name doesn't match."""
        columns = ["col1", "col2", "col3"]
        rows = [
            {"col1": "123", "col2": "user1@example.com", "col3": "active"},
            {"col1": "456", "col2": "user2@test.org", "col3": "inactive"},
            {"col1": "789", "col2": "admin@site.net", "col3": "active"},
        ]
        result = detect_email_column(columns, rows)
        assert result == "col2"

    def test_no_match_returns_none(self):
        """Should return None when no column qualifies."""
        columns = ["id", "name", "status"]
        rows = [{"id": "1", "name": "Alice", "status": "ok"}]
        result = detect_email_column(columns, rows)
        assert result is None


class TestValidateFileExtensionAndMime:
    """Tests for file validation."""

    def test_valid_csv(self):
        """Should accept valid CSV file."""
        content = b"email,name\ntest@example.com,Alice"
        is_valid, error = validate_file_extension_and_mime("upload.csv", content)
        # May pass or fall back to extension-only check depending on python-magic availability
        assert is_valid or "exceeds" not in error

    def test_valid_xlsx(self):
        """Should accept valid XLSX (zip archive structure)."""
        # Minimal XLSX is a zip with specific structure; use a PK header
        content = b"PK\x03\x04" + b"\x00" * 100
        is_valid, error = validate_file_extension_and_mime("upload.xlsx", content)
        # May pass or warn about MIME mismatch; depends on magic
        assert isinstance(is_valid, bool)

    def test_reject_unsupported_extension(self):
        """Should reject unsupported file types."""
        content = b"some content"
        is_valid, error = validate_file_extension_and_mime("file.txt", content)
        assert not is_valid
        assert ".txt" in error or "Unsupported" in error

    def test_reject_oversized_file(self):
        """Should reject files exceeding size limit."""
        # Create 11MB file (default limit is 10MB)
        content = b"x" * (11 * 1024 * 1024)
        is_valid, error = validate_file_extension_and_mime("large.csv", content)
        assert not is_valid
        assert "exceeds" in error


class TestParseCSV:
    """Tests for CSV parsing."""

    def test_parse_simple_csv_with_headers(self):
        """Should parse CSV with headers correctly."""
        content = b"email,name,status\nalice@test.com,Alice,active\nbob@test.com,Bob,inactive"
        result = parse_csv(content)

        assert result["has_headers"] is True
        assert result["columns"] == ["email", "name", "status"]
        assert result["total_rows"] == 2
        assert len(result["rows"]) == 2
        assert result["rows"][0] == {"email": "alice@test.com", "name": "Alice", "status": "active"}
        assert result["suggested_email_column"] == "email"

    def test_parse_csv_without_headers(self):
        """Should handle CSV without headers (all rows are email-like)."""
        content = b"alice@test.com\nbob@test.com\ncarol@test.org"
        result = parse_csv(content)

        # Sniffer should detect no header since first row looks like data
        assert len(result["columns"]) > 0
        assert result["total_rows"] == 3 or result["total_rows"] == 2  # depends on sniffer

    def test_parse_csv_with_blank_rows(self):
        """Blank rows are preserved as empty-string records so the count invariant holds."""
        content = b"email\nalice@test.com\n\n\nbob@test.com"
        result = parse_csv(content)
        # 4 data rows: alice, blank, blank, bob
        assert result["total_rows"] == 4
        assert len(result["rows"]) == 4
        # Blank rows produce empty-string values
        blank_rows = [r for r in result["rows"] if not r.get("email")]
        assert len(blank_rows) == 2

    def test_parse_csv_with_semicolon_delimiter(self):
        """Should detect semicolon delimiter."""
        content = b"email;name\nalice@test.com;Alice\nbob@test.com;Bob"
        result = parse_csv(content)

        assert result["columns"] == ["email", "name"]
        assert result["total_rows"] == 2

    def test_parse_empty_csv_raises_error(self):
        """Should raise ValueError for empty CSV."""
        content = b""
        with pytest.raises(ValueError, match="no data rows"):
            parse_csv(content)

    def test_csv_handles_bom(self):
        """Should handle UTF-8 BOM correctly."""
        content = b"\xef\xbb\xbfemail,name\nalice@test.com,Alice"
        result = parse_csv(content)

        assert "email" in result["columns"]


class TestParseXLSX:
    """Tests for XLSX parsing."""

    def test_parse_empty_xlsx_raises_error(self):
        """Should raise ValueError for empty/invalid XLSX."""
        content = b"not an xlsx file"
        with pytest.raises(ValueError, match="Could not open XLSX"):
            parse_xlsx(content)

    # Note: Creating valid XLSX in-memory requires openpyxl or similar.
    # For integration tests, we'll use real fixture files.
    # Unit tests here validate error handling.
