"""
Verification worker — runs email verification jobs in background threads.

Uses a bounded ThreadPoolExecutor to prevent resource exhaustion.
"""
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any

from app.config import settings
from app.services.input_store import get_input
from app.services.job_store import get_job, start_job, update_job_progress, complete_job, fail_job
from app.services.verifier import verify_email, EmailStatus

logger = logging.getLogger(__name__)

# Global thread pool
_executor: ThreadPoolExecutor | None = None


def get_executor() -> ThreadPoolExecutor:
    """
    Get or create the global ThreadPoolExecutor.
    """
    global _executor
    if _executor is None:
        _executor = ThreadPoolExecutor(
            max_workers=settings.MAX_WORKERS,
            thread_name_prefix="verify_"
        )
        logger.info("Initialized verification thread pool with %d workers", settings.MAX_WORKERS)
    return _executor


def _verify_batch(
    job_id: str,
    emails: List[str],
    check_dns: bool,
    exclude_disposable: bool,
) -> None:
    """
    Worker function that runs in a background thread.

    Verifies all emails in the batch, updates progress periodically, and stores final results.
    """
    try:
        job = get_job(job_id)
        if not job:
            logger.error("Job %s not found — cannot verify", job_id)
            return

        logger.info("Starting verification for job %s (%d emails)", job_id, len(emails))
        start_job(job_id, len(emails))

        seen_emails = set()
        results: List[Dict[str, Any]] = []
        counts = {
            EmailStatus.VALID: 0,
            EmailStatus.INVALID: 0,
            EmailStatus.DUPLICATE: 0,
            EmailStatus.DISPOSABLE: 0,
            EmailStatus.UNKNOWN: 0,
            EmailStatus.RISKY: 0,
        }

        for idx, email in enumerate(emails, start=1):
            # Check for cancellation
            job = get_job(job_id)
            if job and job.status == "cancelled":
                logger.info("Job %s was cancelled — stopping verification", job_id)
                return

            # Verify email
            result = verify_email(
                email=email,
                seen_emails=seen_emails,
                check_dns_enabled=check_dns,
                exclude_disposable=exclude_disposable,
            )

            # Store result
            results.append({
                "email": result.email,
                "status": result.status,
                "reason": result.reason,
                "row_number": idx,
            })

            # Update counts
            counts[result.status] = counts.get(result.status, 0) + 1

            # Update progress every 10 records or at the end
            if idx % 10 == 0 or idx == len(emails):
                update_job_progress(job_id, idx, dict(counts))

            # Rate limiting: sleep between requests (if configured and DNS enabled)
            if settings.REQUEST_DELAY > 0 and check_dns:
                time.sleep(settings.REQUEST_DELAY)

        # Mark job as completed
        complete_job(job_id, results, counts)
        logger.info("Job %s completed successfully", job_id)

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
    Start a verification job in a background thread.

    Retrieves the input data, extracts emails from the specified column,
    and submits the verification task to the thread pool.
    """
    # Retrieve input data
    input_data = get_input(input_id)
    if not input_data:
        fail_job(
            job_id,
            f"Input '{input_id}' not found — the server may have restarted. "
            "Please re-upload your file and start a new verification."
        )
        return

    parsed = input_data["parsed_data"]
    rows = parsed["rows"]
    emails = [row.get(email_column, "").strip() for row in rows]
    emails = [e for e in emails if e]  # Remove empty strings

    if not emails:
        fail_job(job_id, "No emails found in the specified column")
        return

    # Submit to thread pool
    executor = get_executor()
    executor.submit(_verify_batch, job_id, emails, check_dns, exclude_disposable)
    logger.info("Submitted job %s to thread pool (%d emails)", job_id, len(emails))
