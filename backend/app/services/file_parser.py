"""
File parsing service for CSV and XLSX uploads.

Parsing priority: embedded data → headers → email column auto-detection.
Security: validates extension + MIME type, enforces size limits, uses safe temp paths.
"""
import io
import re
import csv
import logging
import tempfile
import os
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any

import pandas as pd

try:
    import magic as _magic
    _MAGIC_AVAILABLE = True
except (ImportError, OSError):
    _magic = None  # type: ignore
    _MAGIC_AVAILABLE = False

from app.config import settings

logger = logging.getLogger(__name__)

# Columns that likely contain email addresses
# Pattern groups ordered by specificity (highest priority first)
_EMAIL_PATTERNS_PRIORITY = [
    # Tier 1: exactly contains "email" or "e-mail" or "e_mail"
    re.compile(r'(^|[_\-\s])?(e[_\-]?mail)([_\-\s]|$)', re.IGNORECASE),
    # Tier 2: "correo" (Spanish for email)
    re.compile(r'correo', re.IGNORECASE),
    # Tier 3: words that sometimes hold emails: recipient, contact
    re.compile(r'(^|[_\-\s])(recipient|contact)[_\-\s]?(email|mail|address)?([_\-\s]|$)', re.IGNORECASE),
    # Tier 4: very broad — user/usuario (lowest priority, only used when nothing else matches)
    re.compile(r'(^|[_\-\s])(user|usuario)([_\-\s]|$)', re.IGNORECASE),
]

# Allowed file extensions and their expected MIME types
ALLOWED_EXTENSIONS = {
    ".csv": {"text/csv", "text/plain", "application/csv", "application/octet-stream"},
    ".xlsx": {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/octet-stream",
        "application/zip",   # xlsx is a zip archive
    },
}

# Basic email pattern for column value detection (permissive — full validation later)
_EMAIL_LOOKALIKE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def detect_email_column(columns: List[str], sample_rows: List[Dict[str, Any]]) -> Optional[str]:
    """
    Return the most likely email column name.

    Strategy:
    1. Name match — column whose name matches one of the priority tiers (Tier 1 wins).
    2. Value match — column where the majority of non-empty sample values look like emails.
    Returns the first match found, or None if no column qualifies.
    """
    # Strategy 1: name-based, by priority tier
    for pattern in _EMAIL_PATTERNS_PRIORITY:
        for col in columns:
            if pattern.search(str(col)):
                return col

    # Strategy 2: value-based (at least 60 % of non-empty samples look like emails)
    for col in columns:
        values = [str(row.get(col, "")) for row in sample_rows if row.get(col)]
        if not values:
            continue
        email_like = sum(1 for v in values if _EMAIL_LOOKALIKE.match(v.strip()))
        if email_like / len(values) >= 0.6:
            return col

    return None


def validate_file_extension_and_mime(filename: str, content: bytes) -> Tuple[bool, str]:
    """
    Return (is_valid, error_message).

    Validates:
    - Extension is .csv or .xlsx.
    - MIME type matches the extension.
    - File size is within settings.MAX_FILE_SIZE_MB.
    """
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        return False, f"Unsupported file type '{suffix}'. Allowed: .csv, .xlsx"

    size_bytes = len(content)
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if size_bytes > max_bytes:
        return False, (
            f"File size {size_bytes / 1024 / 1024:.1f} MB exceeds "
            f"limit of {settings.MAX_FILE_SIZE_MB} MB"
        )

    # MIME detection on the first 2 KB is sufficient
    try:
        if _MAGIC_AVAILABLE and _magic is not None:
            mime = _magic.from_buffer(content[:2048], mime=True)
        else:
            logger.warning("python-magic unavailable — skipping MIME check for %s", filename)
            return True, ""
    except Exception:
        # If libmagic is unavailable fall back to extension-only check with a warning
        logger.warning("python-magic failed — skipping MIME check for %s", filename)
        return True, ""

    if mime not in ALLOWED_EXTENSIONS[suffix]:
        return False, (
            f"File MIME type '{mime}' does not match extension '{suffix}'"
        )

    return True, ""


def _safe_str(value: Any) -> str:
    """Convert a cell value to a stripped string; return empty string for nulls."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return str(value).strip()


def parse_csv(content: bytes, filename: str = "upload.csv") -> Dict[str, Any]:
    """
    Parse a CSV file from raw bytes.

    Returns a dict with:
        columns: list[str]
        rows: list[dict]          — all rows as dicts
        total_rows: int           — data rows (excluding header)
        has_headers: bool
        suggested_email_column: str | None
        preview_rows: list[dict]  — first 10 rows

    Raises ValueError on completely unparseable input.
    """
    text = content.decode("utf-8-sig", errors="replace")  # handle BOM
    sample = text[:4096]

    # Detect delimiter
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ","  # safe fallback

    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    # Read ALL rows, including blank ones — blank rows are real input records
    # and must be counted in total_rows so that sum(counts) == total_rows holds.
    all_rows: List[List[str]] = list(reader)

    # Strip completely empty lines (zero tokens or all-whitespace) ONLY for the
    # purpose of detecting headers and width.  We keep them in the data.
    non_blank_rows: List[List[str]] = [
        row for row in all_rows if any(cell.strip() for cell in row)
    ]

    if not non_blank_rows:
        raise ValueError("CSV file contains no data rows")

    # Heuristic header detection uses non-blank rows only
    first_row = non_blank_rows[0]
    first_row_has_email_values = any(_EMAIL_LOOKALIKE.match(cell.strip()) for cell in first_row)
    has_headers = not first_row_has_email_values and len(non_blank_rows) > 1

    if has_headers:
        raw_headers = non_blank_rows[0]
        headers = []
        for i, h in enumerate(raw_headers):
            name = h.strip() or f"Column_{i + 1}"
            headers.append(name)
        # Data rows = everything after the header row in the full (including blank) list.
        # We find the header row by its position in all_rows.
        header_line = non_blank_rows[0]
        header_idx = next(
            i for i, row in enumerate(all_rows) if row == header_line
        )
        data_rows_raw = all_rows[header_idx + 1:]
    else:
        width = len(non_blank_rows[0])
        headers = [f"Column_{i + 1}" for i in range(width)]
        data_rows_raw = all_rows

    if len(data_rows_raw) > settings.MAX_RECORDS:
        logger.warning(
            "File %s has %d rows — truncating to %d",
            filename, len(data_rows_raw), settings.MAX_RECORDS,
        )
        data_rows_raw = data_rows_raw[: settings.MAX_RECORDS]

    # Build dicts. Blank rows ([] or all-empty cells) are preserved as
    # all-empty-string dicts so they are counted as invalid by the worker.
    n = len(headers)
    rows: List[Dict[str, str]] = []
    for raw in data_rows_raw:
        padded = (raw + [""] * n)[:n]
        rows.append(dict(zip(headers, [c.strip() for c in padded])))

    suggested = detect_email_column(headers, rows[:20])

    return {
        "columns": headers,
        "rows": rows,
        "total_rows": len(rows),
        "has_headers": has_headers,
        "suggested_email_column": suggested,
        "preview_rows": rows[:10],
    }


def parse_xlsx(content: bytes, filename: str = "upload.xlsx") -> Dict[str, Any]:
    """
    Parse an XLSX file from raw bytes.

    Uses the first non-empty sheet. Reads up to MAX_RECORDS data rows.
    Returns the same dict shape as parse_csv.
    """
    try:
        xls = pd.ExcelFile(io.BytesIO(content))
    except Exception as exc:
        raise ValueError(f"Could not open XLSX file: {exc}") from exc

    # Pick the first non-empty sheet
    df: Optional[pd.DataFrame] = None
    for sheet_name in xls.sheet_names:
        candidate = xls.parse(sheet_name, header=None)
        if not candidate.empty:
            df = candidate
            break

    if df is None or df.empty:
        raise ValueError("XLSX file contains no data")

    # Heuristic header detection: check if the first row looks like labels
    first_row = [_safe_str(v) for v in df.iloc[0]]
    has_headers = not all(_EMAIL_LOOKALIKE.match(v) for v in first_row if v)

    if has_headers:
        headers = []
        for i, h in enumerate(first_row):
            name = h or f"Column_{i + 1}"
            headers.append(name)
        df = df.iloc[1:].reset_index(drop=True)
    else:
        headers = [f"Column_{i + 1}" for i in range(df.shape[1])]

    # Drop fully empty rows
    df = df.dropna(how="all")

    if len(df) > settings.MAX_RECORDS:
        logger.warning(
            "File %s has %d rows — truncating to %d",
            filename, len(df), settings.MAX_RECORDS,
        )
        df = df.iloc[: settings.MAX_RECORDS]

    rows: List[Dict[str, str]] = []
    for _, row in df.iterrows():
        rows.append({h: _safe_str(v) for h, v in zip(headers, row)})

    suggested = detect_email_column(headers, rows[:20])

    return {
        "columns": headers,
        "rows": rows,
        "total_rows": len(rows),
        "has_headers": has_headers,
        "suggested_email_column": suggested,
        "preview_rows": rows[:10],
    }
