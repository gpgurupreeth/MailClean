"""
Syntax validation for email addresses.

Uses the email-validator library for RFC-compliant validation.
"""
from typing import Tuple

from email_validator import validate_email, EmailNotValidError


def check_syntax(email: str) -> Tuple[bool, str]:
    """
    Validate email syntax against RFC 5321 / 5322.

    Returns (is_valid, reason).
      is_valid: True if syntax is acceptable.
      reason:   Human-readable explanation.

    Does NOT perform DNS lookups — pass check_deliverability=False.
    """
    if not email or not isinstance(email, str):
        return False, "Empty or non-string value"

    stripped = email.strip()
    if not stripped:
        return False, "Empty email after stripping whitespace"

    try:
        result = validate_email(stripped, check_deliverability=False)
        normalized = result.normalized
        return True, f"Valid syntax: {normalized}"
    except EmailNotValidError as exc:
        return False, str(exc)
