"""
DNS and MX record validation.

Uses dnspython to query domain DNS records and MX records.
"""
import logging
from typing import Tuple, List, Optional

import dns.resolver
import dns.exception

from app.config import settings

logger = logging.getLogger(__name__)


def check_dns(domain: str) -> Tuple[bool, str]:
    """
    Check if a domain has any DNS A or AAAA records.

    Returns (has_dns, reason).
      has_dns: True if the domain resolves to an IP.
      reason:  Human-readable explanation.
    """
    if not domain:
        return False, "Empty domain"

    try:
        resolver = dns.resolver.Resolver()
        resolver.timeout = settings.DNS_TIMEOUT
        resolver.lifetime = settings.DNS_TIMEOUT

        # Try A records
        try:
            answers = resolver.resolve(domain, 'A')
            if answers:
                return True, f"DNS A record found: {len(answers)} address(es)"
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
            pass

        # Try AAAA records
        try:
            answers = resolver.resolve(domain, 'AAAA')
            if answers:
                return True, f"DNS AAAA record found: {len(answers)} address(es)"
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
            pass

        return False, "No DNS A or AAAA records found"

    except dns.resolver.NXDOMAIN:
        return False, "Domain does not exist (NXDOMAIN)"
    except dns.resolver.NoNameservers:
        return False, "No nameservers available"
    except dns.exception.Timeout:
        return False, f"DNS lookup timeout ({settings.DNS_TIMEOUT}s)"
    except Exception as exc:
        logger.warning("DNS check failed for %s: %s", domain, exc)
        return False, f"DNS check error: {type(exc).__name__}"


def check_mx(domain: str) -> Tuple[bool, List[str], str]:
    """
    Check if a domain has MX (Mail Exchange) records.

    Returns (has_mx, mx_hosts, reason).
      has_mx:   True if MX records exist.
      mx_hosts: List of MX host names (sorted by priority).
      reason:   Human-readable explanation.
    """
    if not domain:
        return False, [], "Empty domain"

    try:
        resolver = dns.resolver.Resolver()
        resolver.timeout = settings.MX_TIMEOUT
        resolver.lifetime = settings.MX_TIMEOUT

        answers = resolver.resolve(domain, 'MX')
        if not answers:
            return False, [], "No MX records found"

        # Sort by priority (lower = higher priority)
        mx_records = sorted(answers, key=lambda r: r.preference)
        mx_hosts = [str(r.exchange).rstrip('.') for r in mx_records]

        return True, mx_hosts, f"MX records found: {len(mx_hosts)} host(s)"

    except dns.resolver.NoAnswer:
        return False, [], "No MX records in DNS response"
    except dns.resolver.NXDOMAIN:
        return False, [], "Domain does not exist (NXDOMAIN)"
    except dns.resolver.NoNameservers:
        return False, [], "No nameservers available"
    except dns.exception.Timeout:
        return False, [], f"MX lookup timeout ({settings.MX_TIMEOUT}s)"
    except Exception as exc:
        logger.warning("MX check failed for %s: %s", domain, exc)
        return False, [], f"MX check error: {type(exc).__name__}"
