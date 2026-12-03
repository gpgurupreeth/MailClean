"""
Unit tests for disposable domain detection.
"""
import pytest
from app.services.verifier.disposable import is_disposable, get_disposable_domain_count


class TestIsDisposable:
    """Tests for disposable domain detection."""

    def test_known_disposable_domain(self):
        """Should detect known disposable domain."""
        flag, reason = is_disposable("mailinator.com")
        assert flag is True
        assert "mailinator.com" in reason

    def test_known_disposable_guerrillamail(self):
        """Should detect guerrillamail.com as disposable."""
        flag, _ = is_disposable("guerrillamail.com")
        assert flag is True

    def test_known_disposable_yopmail(self):
        """Should detect yopmail.com as disposable."""
        flag, _ = is_disposable("yopmail.com")
        assert flag is True

    def test_legitimate_domain(self):
        """Should not flag legitimate domains."""
        flag, _ = is_disposable("gmail.com")
        assert flag is False

    def test_legitimate_domain_yahoo(self):
        """Should not flag Yahoo."""
        flag, _ = is_disposable("yahoo.com")
        assert flag is False

    def test_case_insensitive(self):
        """Should be case-insensitive."""
        flag_lower, _ = is_disposable("mailinator.com")
        flag_upper, _ = is_disposable("MAILINATOR.COM")
        flag_mixed, _ = is_disposable("Mailinator.Com")
        assert flag_lower == flag_upper == flag_mixed is True

    def test_empty_domain(self):
        """Should handle empty domain gracefully."""
        flag, reason = is_disposable("")
        assert flag is False
        assert "empty" in reason.lower()

    def test_domain_count_positive(self):
        """Should load at least some disposable domains."""
        count = get_disposable_domain_count()
        assert count > 0
