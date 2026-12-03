"""
Unit tests for the email classifier.

All DNS/MX results are injected directly — no network calls in these tests.
"""
import pytest
from app.services.verifier.classifier import classify, EmailStatus


def _classify(
    email="user@example.com",
    syntax_valid=True,
    syntax_reason="Valid syntax",
    is_disposable=False,
    disposable_reason="Not disposable",
    is_duplicate=False,
    dns_valid=True,
    dns_reason="DNS ok",
    mx_valid=True,
    mx_reason="MX ok",
    mx_hosts=["mx.example.com"],
    check_dns=True,
    exclude_disposable=True,
):
    """Helper to call classify() with safe defaults."""
    return classify(
        email=email,
        syntax_valid=syntax_valid,
        syntax_reason=syntax_reason,
        is_disposable=is_disposable,
        disposable_reason=disposable_reason,
        is_duplicate=is_duplicate,
        dns_valid=dns_valid,
        dns_reason=dns_reason,
        mx_valid=mx_valid,
        mx_reason=mx_reason,
        mx_hosts=mx_hosts,
        check_dns=check_dns,
        exclude_disposable=exclude_disposable,
    )


class TestClassifier:
    """Tests for the classification engine."""

    def test_valid_email(self):
        """All checks pass → VALID."""
        result = _classify()
        assert result.status == EmailStatus.VALID

    def test_invalid_syntax(self):
        """Syntax failure → INVALID regardless of other checks."""
        result = _classify(syntax_valid=False, syntax_reason="Bad format")
        assert result.status == EmailStatus.INVALID
        assert "Bad format" in result.reason

    def test_duplicate_email(self):
        """Duplicate after valid syntax → DUPLICATE."""
        result = _classify(is_duplicate=True)
        assert result.status == EmailStatus.DUPLICATE
        assert "duplicate" in result.reason.lower()

    def test_disposable_email(self):
        """Disposable domain with exclusion enabled → DISPOSABLE."""
        result = _classify(
            is_disposable=True,
            disposable_reason="Known disposable: mailinator.com",
        )
        assert result.status == EmailStatus.DISPOSABLE
        assert "mailinator.com" in result.reason

    def test_disposable_excluded_disabled(self):
        """Disposable domain with exclusion disabled → VALID."""
        result = _classify(is_disposable=True, exclude_disposable=False)
        assert result.status == EmailStatus.VALID

    def test_no_mx_records(self):
        """Valid syntax, no MX records → INVALID."""
        result = _classify(mx_valid=False, mx_reason="No MX records found")
        assert result.status == EmailStatus.INVALID
        assert "MX" in result.reason or "mx" in result.reason.lower()

    def test_dns_nxdomain(self):
        """Domain does not exist (NXDOMAIN) → INVALID."""
        result = _classify(
            dns_valid=False,
            dns_reason="Domain does not exist (NXDOMAIN)",
            mx_valid=False,
            mx_reason="Domain does not exist (NXDOMAIN)",
        )
        assert result.status == EmailStatus.INVALID
        assert "does not exist" in result.reason.lower()

    def test_dns_timeout_becomes_unknown(self):
        """DNS timeout → UNKNOWN."""
        result = _classify(
            dns_valid=False,
            dns_reason="DNS lookup timeout (5s)",
            mx_valid=False,
            mx_reason="MX lookup timeout (5s)",
        )
        assert result.status == EmailStatus.UNKNOWN

    def test_mx_exists_but_no_a_record(self):
        """MX ok but no DNS A/AAAA records → RISKY."""
        result = _classify(
            dns_valid=False,
            dns_reason="No DNS A or AAAA records found",
            mx_valid=True,
        )
        assert result.status == EmailStatus.RISKY
        assert "catch-all" in result.reason.lower() or "risky" in result.status

    def test_dns_check_disabled(self):
        """When DNS checks disabled, valid syntax → VALID."""
        result = _classify(
            check_dns=False,
            dns_valid=None,
            mx_valid=None,
            mx_hosts=[],
        )
        assert result.status == EmailStatus.VALID
        assert "disabled" in result.reason.lower()

    def test_invalid_before_duplicate(self):
        """Syntax failure takes priority over duplicate."""
        result = _classify(syntax_valid=False, is_duplicate=True)
        assert result.status == EmailStatus.INVALID

    def test_duplicate_before_disposable(self):
        """Duplicate takes priority over disposable."""
        result = _classify(is_duplicate=True, is_disposable=True)
        assert result.status == EmailStatus.DUPLICATE

    def test_result_stores_email(self):
        """Result should store the original email."""
        result = _classify(email="test@example.com")
        assert result.email == "test@example.com"

    def test_result_stores_mx_hosts(self):
        """Result should store MX host list."""
        result = _classify(mx_hosts=["mx1.example.com", "mx2.example.com"])
        assert len(result.mx_hosts) == 2
