"""
Email classification engine.

Assembles the results of syntax, DNS, MX, and disposable checks
into a single EmailStatus classification.

Classification rules (in priority order):
  1. INVALID  — syntax check failed
  2. DISPOSABLE — domain is in the disposable list (if check enabled)
  3. DUPLICATE — email was seen earlier in the same batch
  4. INVALID  — no MX records (and DNS check is enabled)
  5. RISKY    — no DNS A/AAAA records but MX records found (unusual)
  6. UNKNOWN  — DNS/MX lookup timed out or errored
  7. VALID    — all checks passed
"""
from dataclasses import dataclass, field
from typing import Optional, List


class EmailStatus:
    VALID      = "valid"
    INVALID    = "invalid"
    DUPLICATE  = "duplicate"
    DISPOSABLE = "disposable"
    UNKNOWN    = "unknown"
    RISKY      = "risky"


@dataclass
class VerificationResult:
    """Full result for one email address."""
    email: str
    status: str = EmailStatus.UNKNOWN
    reason: str = ""

    # Intermediate check results
    syntax_valid: bool = False
    dns_valid: Optional[bool] = None     # None = not checked
    mx_valid: Optional[bool] = None      # None = not checked
    mx_hosts: List[str] = field(default_factory=list)
    is_disposable: bool = False
    is_duplicate: bool = False


def classify(
    email: str,
    syntax_valid: bool,
    syntax_reason: str,
    is_disposable: bool,
    disposable_reason: str,
    is_duplicate: bool,
    dns_valid: Optional[bool],
    dns_reason: str,
    mx_valid: Optional[bool],
    mx_reason: str,
    mx_hosts: List[str],
    check_dns: bool = True,
    exclude_disposable: bool = True,
) -> VerificationResult:
    """
    Apply classification rules and return a VerificationResult.
    """
    result = VerificationResult(
        email=email,
        syntax_valid=syntax_valid,
        dns_valid=dns_valid,
        mx_valid=mx_valid,
        mx_hosts=mx_hosts,
        is_disposable=is_disposable,
        is_duplicate=is_duplicate,
    )

    # Rule 1: Syntax failure → INVALID (highest priority)
    if not syntax_valid:
        result.status = EmailStatus.INVALID
        result.reason = syntax_reason
        return result

    # Rule 2: Duplicate → DUPLICATE (checked before domain checks)
    if is_duplicate:
        result.status = EmailStatus.DUPLICATE
        result.reason = "Duplicate of earlier record in this batch"
        return result

    # Rule 3: Disposable domain → DISPOSABLE
    if is_disposable and exclude_disposable:
        result.status = EmailStatus.DISPOSABLE
        result.reason = disposable_reason
        return result

    # Rules 4–7 apply only when DNS checks are enabled
    if not check_dns:
        result.status = EmailStatus.VALID
        result.reason = "Syntax valid (DNS checks disabled)"
        return result

    # Rule 4: DNS timeout / error on both DNS and MX → UNKNOWN
    if dns_valid is False and mx_valid is False:
        # Distinguish between "doesn't exist" vs "timed out / error"
        if "NXDOMAIN" in dns_reason or "does not exist" in dns_reason:
            result.status = EmailStatus.INVALID
            result.reason = f"Domain does not exist: {dns_reason}"
        else:
            result.status = EmailStatus.UNKNOWN
            result.reason = f"Cannot verify domain: {dns_reason}"
        return result

    # Rule 5: No MX records → INVALID (can't receive email)
    if mx_valid is False:
        if "NXDOMAIN" in mx_reason or "does not exist" in mx_reason:
            result.status = EmailStatus.INVALID
            result.reason = "Domain does not exist"
        else:
            result.status = EmailStatus.INVALID
            result.reason = f"No MX records: cannot receive email. {mx_reason}"
        return result

    # Rule 6: DNS resolves but no MX timeout/error
    if mx_valid is None:
        result.status = EmailStatus.UNKNOWN
        result.reason = "MX lookup inconclusive"
        return result

    # Rule 7: DNS ok but no A/AAAA records (MX host resolves, DNS doesn't — unusual)
    if dns_valid is False and mx_valid is True:
        result.status = EmailStatus.RISKY
        result.reason = "MX records found but no A/AAAA records for domain — may be catch-all"
        return result

    # Rule 8: Everything passed → VALID
    result.status = EmailStatus.VALID
    result.reason = f"Valid: syntax ok, MX records found ({len(mx_hosts)} host(s))"
    return result
