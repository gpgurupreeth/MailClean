"""
Verification worker — runs email verification jobs in background threads.

Invariant maintained here:
  sum(counts.values()) == input_total at job completion.

Every input row produces exactly one result with one classification.
Blank email cells are classified as INVALID (reason: "Empty email value").
"""
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any, Tuple

from app.config import settings
from app.services.input_store import get_input
from app.services.job_store import (
    get_job, start_job, update_job_progress, complete_job, fail_job,
    ALL_STATUSES, _zero_counts,
)
from app.services.verifier import verify_email, EmailStatus

logger = logging.getLogger(__name__)

# Global thread pool
_executor: ThreadPoolExecutor | None = None


def get_executor() -> ThreadPoolExecutor:
    """Get or create the global ThreadPoolExecutor."""
    global _executor
    if _executor is None:
        _executor = ThreadPoolExecutor(
            max_workers=settings.MAX_WORKERS,
            thread_name_prefix="verify_"
        )
        logger.info("Initialized verification thread pool with %d workers", settings.MAX_WORKERS)
    return _executor


def _extract_email_rows(
    rows: List[Dict[str, Any]],
    email_column: str,
) -> List[Tuple[int, str]]:
    """
    Return (row_number, raw_email_value) for every row, including blank ones.

    row_number is 1-based to match the input preview display.
    Blank values are returned as empty strings — the caller classifies them as INVALID.
    """
    return [(idx + 1, row.get(email_column, "") or "") for idx, row in enumerate(rows)]


def _verify_batch(
    job_id: str,
    email_rows: List[Tuple[int, str]],   # (row_number, raw_value)
    input_total: int,
    check_dns: bool,
    exclude_disposable: bool,
) -> None:
    """
    Worker function that runs in a background thread.

    Processes every row — blank cells are classified as INVALID immediately.
    Updates progress every 10 rows and stores final results with verified count invariant.
    """
    try:
        job = get_job(job_id)
        if not job:
            logger.error("Job %s not found — cannot verify", job_id)
            return

        logger.info(
            "Starting verification for job %s (%d input rows)", job_id, input_total
        )
        start_job(job_id, input_total)

        seen_emails: set = set()
        results: List[Dict[str, Any]] = []
        counts = _zero_counts()

        for idx, (row_number, raw_value) in enumerate(email_rows, start=1):
            # Respect cancellation before each row
            current_job = get_job(job_id)
            if current_job and current_job.status == "cancelled":
                logger.info("Job %s cancelled at row %d", job_id, idx)
                return

            # Blank cell → INVALID immediately, no engine call needed
            if not raw_value.strip():
                result_dict = {
                    "email": "",
                    "status": EmailStatus.INVALID,
                    "reason": "Empty email value in this row",
                    "row_number": row_number,
                }
            else:
                result = verify_email(
                    email=raw_value.strip(),
                    seen_emails=seen_emails,
                    check_dns_enabled=check_dns,
                    exclude_disposable=exclude_disposable,
                )
                result_dict = {
                    "email": result.email,
                    "status": result.status,
                    "reason": result.reason,
                    "row_number": row_number,
                }

            results.append(result_dict)
            status_key = result_dict["status"]

            # Guard against an unexpected status value from the engine
            if status_key not in counts:
                logger.warning(
                    "Job %s: unrecognised status %r for row %d — recording as 'invalid'",
                    job_id, status_key, row_number,
                )
                result_dict["status"] = EmailStatus.INVALID
                result_dict["reason"] += f" [original status: {status_key}]"
                status_key = EmailStatus.INVALID

            counts[status_key] += 1

            # Push progress every 10 rows or at the last row
            if idx % 10 == 0 or idx == len(email_rows):
                update_job_progress(job_id, idx, dict(counts))

            # Rate-limit DNS requests
            if settings.REQUEST_DELAY > 0 and check_dns and raw_value.strip():
                time.sleep(settings.REQUEST_DELAY)

        # Final assertion before writing
        counts_sum = sum(counts.values())
        if counts_sum != input_total:
            logger.error(
                "Job %s: invariant violated before complete_job — "
                "counts_sum=%d, input_total=%d, len(results)=%d",
                job_id, counts_sum, input_total, len(results),
            )

        complete_job(job_id, results, counts, input_total)
        logger.info(
            "Job %s completed: %d/%d rows classified, sum(counts)=%d",
            job_id, len(results), input_total, counts_sum,
        )

    except Exception as exc:
        logger.exception("Job %s failed with exception", job_id)
        fail_job(job_id, str(exc))


def start_verification_job(
    job_id: str,
    input_id: str,
    email_column: str,
    check_dns: bool,
    exclude_disposable: bool,
) -> None:
    """
    Retrieve input data, build the row list (preserving blanks), submit to thread pool.
    """
    input_data = get_input(input_id)
    if not input_data:
        fail_job(
            job_id,
            f"Input '{input_id}' not found — the server may have restarted. "
            "Please re-upload your file and start a new verification.",
        )
        return

    parsed = input_data["parsed_data"]
    rows = parsed["rows"]

    if not rows:
        fail_job(job_id, "The uploaded input contains no data rows.")
        return

    # Build (row_number, raw_value) pairs — EVERY row, blank values included
    email_rows = _extract_email_rows(rows, email_column)
    input_total = len(email_rows)   # authoritative denominator

    executor = get_executor()
    executor.submit(
        _verify_batch, job_id, email_rows, input_total, check_dns, exclude_disposable
    )
    logger.info(
        "Submitted job %s to thread pool (%d rows, %d non-blank emails)",
        job_id,
        input_total,
        sum(1 for _, v in email_rows if v.strip()),
    )
