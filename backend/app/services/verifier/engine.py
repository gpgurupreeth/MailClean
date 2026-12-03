"""
Email verification engine.

Orchestrates syntax, DNS, MX, disposable, and duplicate checks.
Returns a VerificationResult with status (valid, invalid, duplicate, disposable, unknown, risky).
"""
import logging
from typing import Set

from app.services.verifier.syntax import check_syntax
from app.services.verifier.dns_check import check_dns, check_mx
from app.services.verifier.disposable import is_disposable
from app.services.verifier.classifier import classify, VerificationResult

logger = logging.getLogger(__name__)


def verify_email(
    email: str,
    seen_emails: Set[str],
    check_dns_enabled: bool = True,
    exclude_disposable: bool = True,
) -> VerificationResult:
    """
    Verify a single email address.

    Args:
        email: The email address to verify.
        seen_emails: Set of lowercased emails already processed (for duplicate detection).
        check_dns_enabled: If True, perform DNS and MX checks.
        exclude_disposable: If True, classify disposable domains as DISPOSABLE status.

    Returns:
        VerificationResult with status and detailed check results.

    Side effect:
        Adds the lowercased email to seen_emails if syntax is valid.
    """
    # Step 1: Syntax validation (always performed)
    syntax_valid, syntax_reason = check_syntax(email)

    if not syntax_valid:
        return classify(
            email=email,
            syntax_valid=False,
            syntax_reason=syntax_reason,
            is_disposable=False,
            disposable_reason="",
            is_duplicate=False,
            dns_valid=None,
            dns_reason="",
            mx_valid=None,
            mx_reason="",
            mx_hosts=[],
            check_dns=check_dns_enabled,
            exclude_disposable=exclude_disposable,
        )

    # Extract domain from email
    local, domain = email.rsplit('@', 1)

    # Step 2: Duplicate detection (case-insensitive)
    email_lower = email.lower()
    is_duplicate_flag = email_lower in seen_emails
    if not is_duplicate_flag:
        seen_emails.add(email_lower)

    # Step 3: Disposable domain check
    is_disposable_flag, disposable_reason = is_disposable(domain)

    # Step 4: DNS check (if enabled)
    dns_valid = None
    dns_reason = ""
    if check_dns_enabled:
        dns_valid, dns_reason = check_dns(domain)

    # Step 5: MX check (if DNS check enabled)
    mx_valid = None
    mx_reason = ""
    mx_hosts = []
    if check_dns_enabled:
        mx_valid, mx_hosts, mx_reason = check_mx(domain)

    # Step 6: Classify
    return classify(
        email=email,
        syntax_valid=True,
        syntax_reason=syntax_reason,
        is_disposable=is_disposable_flag,
        disposable_reason=disposable_reason,
        is_duplicate=is_duplicate_flag,
        dns_valid=dns_valid,
        dns_reason=dns_reason,
        mx_valid=mx_valid,
        mx_reason=mx_reason,
        mx_hosts=mx_hosts,
        check_dns=check_dns_enabled,
        exclude_disposable=exclude_disposable,
    )
