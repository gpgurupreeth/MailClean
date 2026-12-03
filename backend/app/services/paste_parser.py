"""
Parse pasted email lists.

Supports newline, comma, and semicolon separators. Deduplicates and strips whitespace.
"""
import re
from typing import List

# Split on newline, comma, semicolon, or whitespace
_SPLIT_PATTERN = re.compile(r'[\n,;\s]+')


def parse_pasted_emails(content: str) -> List[str]:
    """
    Split pasted content into individual email strings.

    - Splits on newline, comma, semicolon, or whitespace.
    - Strips leading/trailing whitespace.
    - Removes duplicates (case-insensitive).
    - Preserves insertion order (first occurrence wins).
    - Returns list of unique non-empty strings.

    Does NOT validate email format here — that happens later in the verification engine.
    """
    tokens = _SPLIT_PATTERN.split(content)
    seen_lower = set()
    unique = []
    for token in tokens:
        cleaned = token.strip()
        if not cleaned:
            continue
        lower = cleaned.lower()
        if lower not in seen_lower:
            seen_lower.add(lower)
            unique.append(cleaned)
    return unique
