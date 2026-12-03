"""
Disposable email domain detection.

Loads a list of known disposable domains from app/data/disposable_domains.txt.
"""
import logging
from pathlib import Path
from typing import Set, Tuple

logger = logging.getLogger(__name__)

# Cache of disposable domains
_DISPOSABLE_DOMAINS: Set[str] = set()
_LOADED = False


def _load_disposable_domains() -> Set[str]:
    """
    Load disposable domains from data/disposable_domains.txt.

    Returns a set of lowercased domain names.
    Skips blank lines and lines starting with #.
    """
    domains = set()
    data_file = Path(__file__).parent.parent.parent / "data" / "disposable_domains.txt"

    if not data_file.exists():
        logger.warning("Disposable domains file not found: %s", data_file)
        return domains

    try:
        with open(data_file, 'r', encoding='utf-8') as f:
            for line in f:
                stripped = line.strip()
                if stripped and not stripped.startswith('#'):
                    domains.add(stripped.lower())

        logger.info("Loaded %d disposable domains from %s", len(domains), data_file)
    except Exception as exc:
        logger.error("Failed to load disposable domains: %s", exc)

    return domains


def ensure_loaded():
    """Ensure disposable domains are loaded into memory."""
    global _DISPOSABLE_DOMAINS, _LOADED
    if not _LOADED:
        _DISPOSABLE_DOMAINS = _load_disposable_domains()
        _LOADED = True


def reload_domains():
    """Force a reload of the disposable domains file (used after file changes)."""
    global _DISPOSABLE_DOMAINS, _LOADED
    _LOADED = False
    ensure_loaded()


def is_disposable(domain: str) -> Tuple[bool, str]:
    """
    Check if a domain is a known disposable email provider.

    Returns (is_disposable, reason).
      is_disposable: True if the domain is in the disposable list.
      reason:        Human-readable explanation.
    """
    ensure_loaded()

    if not domain:
        return False, "Empty domain"

    lower = domain.lower()
    if lower in _DISPOSABLE_DOMAINS:
        return True, f"Known disposable domain: {domain}"

    return False, "Not a known disposable domain"


def get_disposable_domain_count() -> int:
    """Return the number of disposable domains loaded."""
    ensure_loaded()
    return len(_DISPOSABLE_DOMAINS)
