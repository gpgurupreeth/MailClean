"""
Unit tests for paste_parser.py
"""
from app.services.paste_parser import parse_pasted_emails


class TestParsePastedEmails:
    """Tests for pasted email parsing."""

    def test_parse_newline_separated(self):
        """Should split emails by newlines."""
        content = "alice@test.com\nbob@test.com\ncarol@test.org"
        result = parse_pasted_emails(content)
        assert result == ["alice@test.com", "bob@test.com", "carol@test.org"]

    def test_parse_comma_separated(self):
        """Should split emails by commas."""
        content = "alice@test.com, bob@test.com, carol@test.org"
        result = parse_pasted_emails(content)
        assert result == ["alice@test.com", "bob@test.com", "carol@test.org"]

    def test_parse_semicolon_separated(self):
        """Should split emails by semicolons."""
        content = "alice@test.com; bob@test.com; carol@test.org"
        result = parse_pasted_emails(content)
        assert result == ["alice@test.com", "bob@test.com", "carol@test.org"]

    def test_parse_mixed_separators(self):
        """Should handle mixed separators."""
        content = "alice@test.com, bob@test.com\ncarol@test.org; dave@test.net"
        result = parse_pasted_emails(content)
        assert len(result) == 4
        assert "alice@test.com" in result
        assert "dave@test.net" in result

    def test_deduplicate_case_insensitive(self):
        """Should deduplicate emails case-insensitively."""
        content = "Alice@Test.com\nalice@test.com\nALICE@TEST.COM"
        result = parse_pasted_emails(content)
        assert len(result) == 1
        assert result[0] == "Alice@Test.com"  # first occurrence preserved

    def test_strip_whitespace(self):
        """Should strip leading/trailing whitespace."""
        content = "  alice@test.com  \n  bob@test.com  "
        result = parse_pasted_emails(content)
        assert result == ["alice@test.com", "bob@test.com"]

    def test_ignore_empty_entries(self):
        """Should ignore empty strings after splitting."""
        content = "alice@test.com,,,bob@test.com"
        result = parse_pasted_emails(content)
        assert result == ["alice@test.com", "bob@test.com"]

    def test_preserve_insertion_order(self):
        """Should preserve order of first occurrence."""
        content = "charlie@test.com\nalice@test.com\nbob@test.com"
        result = parse_pasted_emails(content)
        assert result == ["charlie@test.com", "alice@test.com", "bob@test.com"]

    def test_handles_single_email(self):
        """Should handle a single email."""
        content = "alice@test.com"
        result = parse_pasted_emails(content)
        assert result == ["alice@test.com"]

    def test_no_validation_performed(self):
        """Should NOT validate email format; accepts any non-empty string."""
        content = "not-an-email, alice@test.com, also-not-valid"
        result = parse_pasted_emails(content)
        assert len(result) == 3
        assert "not-an-email" in result
