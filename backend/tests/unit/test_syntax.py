"""
Unit tests for syntax validation.
"""
import pytest
from app.services.verifier.syntax import check_syntax


class TestCheckSyntax:
    """Tests for email syntax validation."""

    def test_valid_email(self):
        """Should accept valid email addresses."""
        is_valid, reason = check_syntax("alice@example.com")
        assert is_valid is True
        assert "valid" in reason.lower()

    def test_valid_email_with_subdomain(self):
        """Should accept emails with subdomains."""
        is_valid, _ = check_syntax("user@mail.example.com")
        assert is_valid is True

    def test_valid_email_with_plus(self):
        """Should accept + symbol in local part."""
        is_valid, _ = check_syntax("alice+tag@example.com")
        assert is_valid is True

    def test_valid_email_with_dash(self):
        """Should accept dash in domain."""
        is_valid, _ = check_syntax("user@my-domain.com")
        assert is_valid is True

    def test_invalid_missing_at(self):
        """Should reject emails without @ symbol."""
        is_valid, reason = check_syntax("notanemail.com")
        assert is_valid is False
        assert "@" in reason or "must contain" in reason.lower()

    def test_invalid_missing_domain(self):
        """Should reject emails without domain."""
        is_valid, reason = check_syntax("user@")
        assert is_valid is False

    def test_invalid_missing_local(self):
        """Should reject emails without local part."""
        is_valid, reason = check_syntax("@example.com")
        assert is_valid is False

    def test_invalid_multiple_at(self):
        """Should reject emails with multiple @ symbols."""
        is_valid, reason = check_syntax("user@@example.com")
        assert is_valid is False

    def test_invalid_spaces(self):
        """Should reject emails with spaces."""
        is_valid, reason = check_syntax("user name@example.com")
        assert is_valid is False

    def test_empty_string(self):
        """Should reject empty string."""
        is_valid, reason = check_syntax("")
        assert is_valid is False
        assert "empty" in reason.lower()

    def test_whitespace_only(self):
        """Should reject whitespace-only strings."""
        is_valid, reason = check_syntax("   ")
        assert is_valid is False
        assert "empty" in reason.lower()

    def test_none_value(self):
        """Should handle None gracefully."""
        is_valid, reason = check_syntax(None)  # type: ignore
        assert is_valid is False
        assert "empty" in reason.lower() or "non-string" in reason.lower()

    def test_strips_whitespace(self):
        """Should strip leading/trailing whitespace."""
        is_valid, _ = check_syntax("  alice@example.com  ")
        assert is_valid is True
