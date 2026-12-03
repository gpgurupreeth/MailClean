"""
In-memory store for uploaded/pasted inputs.

Manages temporary file lifecycle and input metadata with expiration.
"""
import logging
import tempfile
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Any
from threading import Lock

from app.config import settings

logger = logging.getLogger(__name__)

# In-memory storage for input metadata
# Key: input_id (UUID), Value: metadata dict + parsed data
_store: Dict[str, Dict[str, Any]] = {}
_store_lock = Lock()


def _generate_input_id() -> str:
    """Generate a unique input ID."""
    return str(uuid.uuid4())


def _cleanup_expired() -> None:
    """
    Remove expired entries from the store and delete associated temp files.
    Called automatically on each store operation.
    """
    now = datetime.utcnow()
    expired_ids = []

    with _store_lock:
        for input_id, data in list(_store.items()):
            if data["metadata"]["expires_at"] < now:
                expired_ids.append(input_id)

        for input_id in expired_ids:
            data = _store.pop(input_id)
            temp_path = data.get("temp_file_path")
            if temp_path and Path(temp_path).exists():
                try:
                    Path(temp_path).unlink()
                    logger.info("Deleted expired temp file: %s", temp_path)
                except Exception as exc:
                    logger.warning("Failed to delete temp file %s: %s", temp_path, exc)

    if expired_ids:
        logger.info("Cleaned up %d expired inputs", len(expired_ids))


def save_uploaded_file(
    filename: str,
    content: bytes,
    parsed_data: Dict[str, Any],
) -> str:
    """
    Save uploaded file to temporary storage and store metadata.

    Args:
        filename: Original filename
        content: Raw file bytes
        parsed_data: Dict from parse_csv or parse_xlsx with keys:
            - columns, rows, total_rows, has_headers, suggested_email_column, preview_rows

    Returns:
        input_id (UUID string)
    """
    _cleanup_expired()

    input_id = _generate_input_id()
    expires_at = datetime.utcnow() + timedelta(minutes=settings.JOB_EXPIRATION_MINUTES)

    # Save to temp file with safe naming
    suffix = Path(filename).suffix.lower()
    with tempfile.NamedTemporaryFile(
        mode="wb",
        suffix=suffix,
        delete=False,
        dir=tempfile.gettempdir(),
    ) as tmp:
        tmp.write(content)
        temp_path = tmp.name

    logger.info("Saved temp file for input %s: %s", input_id, temp_path)

    # Build column metadata
    columns_info = []
    for idx, col_name in enumerate(parsed_data["columns"]):
        sample_vals = [
            str(row.get(col_name, ""))
            for row in parsed_data["preview_rows"]
            if row.get(col_name)
        ][:5]
        columns_info.append({
            "name": col_name,
            "index": idx,
            "sample_values": sample_vals,
            "is_email_column": col_name == parsed_data["suggested_email_column"],
        })

    metadata = {
        "input_id": input_id,
        "source_type": "file",
        "filename": filename,
        "file_size_bytes": len(content),
        "total_rows": parsed_data["total_rows"],
        "detected_columns": columns_info,
        "suggested_email_column": parsed_data["suggested_email_column"],
        "created_at": datetime.utcnow(),
        "expires_at": expires_at,
    }

    with _store_lock:
        _store[input_id] = {
            "metadata": metadata,
            "parsed_data": parsed_data,
            "temp_file_path": temp_path,
        }

    return input_id


def save_pasted_emails(emails: list[str]) -> str:
    """
    Store pasted emails in memory.

    Args:
        emails: List of parsed email strings

    Returns:
        input_id (UUID string)
    """
    _cleanup_expired()

    input_id = _generate_input_id()
    expires_at = datetime.utcnow() + timedelta(minutes=settings.JOB_EXPIRATION_MINUTES)

    # Build a simple row structure for consistency with file uploads
    rows = [{"email": email} for email in emails]

    metadata = {
        "input_id": input_id,
        "source_type": "paste",
        "filename": None,
        "file_size_bytes": None,
        "total_rows": len(emails),
        "detected_columns": [
            {
                "name": "email",
                "index": 0,
                "sample_values": emails[:5],
                "is_email_column": True,
            }
        ],
        "suggested_email_column": "email",
        "created_at": datetime.utcnow(),
        "expires_at": expires_at,
    }

    parsed_data = {
        "columns": ["email"],
        "rows": rows,
        "total_rows": len(emails),
        "has_headers": False,
        "suggested_email_column": "email",
        "preview_rows": rows[:10],
    }

    with _store_lock:
        _store[input_id] = {
            "metadata": metadata,
            "parsed_data": parsed_data,
            "temp_file_path": None,
        }

    logger.info("Stored pasted emails for input %s: %d emails", input_id, len(emails))
    return input_id


def get_input(input_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve stored input data by ID.

    Returns None if not found or expired.
    """
    _cleanup_expired()

    with _store_lock:
        return _store.get(input_id)


def delete_input(input_id: str) -> bool:
    """
    Delete an input and its associated temp file.

    Returns True if deleted, False if not found.
    """
    with _store_lock:
        data = _store.pop(input_id, None)
        if not data:
            return False

        temp_path = data.get("temp_file_path")
        if temp_path and Path(temp_path).exists():
            try:
                Path(temp_path).unlink()
                logger.info("Deleted temp file: %s", temp_path)
            except Exception as exc:
                logger.warning("Failed to delete temp file %s: %s", temp_path, exc)

        return True


def get_all_input_ids() -> list[str]:
    """Return list of all active input IDs (for testing/debugging)."""
    _cleanup_expired()
    with _store_lock:
        return list(_store.keys())
