"""
In-memory job store for verification jobs.

Tracks job status (running, completed, failed, cancelled), progress, and results.

Invariant: counts.valid + counts.invalid + counts.duplicate + counts.disposable
           + counts.unknown + counts.risky + counts.unclassified == total (input rows)
"""
import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from threading import Lock
from dataclasses import dataclass, field

from app.config import settings

logger = logging.getLogger(__name__)

_store: Dict[str, "Job"] = {}
_store_lock = Lock()

# All recognised classification statuses.
ALL_STATUSES = ("valid", "invalid", "duplicate", "disposable", "unknown", "risky")


def _zero_counts() -> Dict[str, int]:
    """Return a fresh counts dict with every status initialised to zero."""
    return {s: 0 for s in ALL_STATUSES}


@dataclass
class Job:
    """In-memory representation of a verification job."""
    job_id: str
    input_id: str
    status: str = "idle"  # idle | running | completed | failed | cancelled
    # input_total: the number of rows in the original uploaded file/paste,
    #   including rows whose email cell was blank (they will be counted as invalid).
    # processed: how many of those rows have been classified so far.
    input_total: int = 0
    processed: int = 0
    counts: Dict[str, int] = field(default_factory=_zero_counts)
    results: List[Dict[str, Any]] = field(default_factory=list)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(minutes=settings.JOB_EXPIRATION_MINUTES))

    # ── derived convenience property ──────────────────────────────────────────
    @property
    def total(self) -> int:
        """Alias kept for API response compatibility."""
        return self.input_total

    def counts_sum(self) -> int:
        """Return the sum of all classified rows."""
        return sum(self.counts.values())


def create_job(input_id: str) -> str:
    """Create a new job and return its job_id."""
    _cleanup_expired()

    job_id = str(uuid.uuid4())
    job = Job(job_id=job_id, input_id=input_id)

    with _store_lock:
        _store[job_id] = job

    logger.info("Created job %s for input %s", job_id, input_id)
    return job_id


def get_job(job_id: str) -> Optional[Job]:
    """Retrieve a job by ID. Returns None if not found or expired."""
    _cleanup_expired()

    with _store_lock:
        return _store.get(job_id)


def update_job_progress(job_id: str, processed: int, counts: Dict[str, int]) -> None:
    """Update the progress and counts for a running job."""
    with _store_lock:
        job = _store.get(job_id)
        if job:
            job.processed = processed
            job.counts = dict(counts)  # defensive copy


def complete_job(
    job_id: str,
    results: List[Dict[str, Any]],
    counts: Dict[str, int],
    input_total: int,
) -> None:
    """
    Mark a job as completed and store final results.

    Args:
        results:     Per-row result dicts.
        counts:      Category counts — must sum to input_total.
        input_total: Original input row count (denominator for all percentages).
    """
    with _store_lock:
        job = _store.get(job_id)
        if job:
            counts_sum = sum(counts.values())
            if counts_sum != input_total:
                logger.error(
                    "Job %s count mismatch: sum(counts)=%d != input_total=%d",
                    job_id, counts_sum, input_total,
                )
            job.status = "completed"
            job.input_total = input_total
            job.processed = input_total
            job.results = results
            job.counts = dict(counts)
            job.completed_at = datetime.utcnow()
            logger.info(
                "Job %s completed: %d results, counts sum=%d, input_total=%d",
                job_id, len(results), counts_sum, input_total,
            )


def fail_job(job_id: str, error: str) -> None:
    """Mark a job as failed with an error message."""
    with _store_lock:
        job = _store.get(job_id)
        if job:
            job.status = "failed"
            job.error = error
            job.completed_at = datetime.utcnow()
            logger.error("Job %s failed: %s", job_id, error)


def cancel_job(job_id: str) -> bool:
    """Mark a job as cancelled. Returns True if cancelled."""
    with _store_lock:
        job = _store.get(job_id)
        if job and job.status == "running":
            job.status = "cancelled"
            job.completed_at = datetime.utcnow()
            logger.info("Job %s cancelled", job_id)
            return True
        return False


def start_job(job_id: str, input_total: int) -> None:
    """
    Mark a job as started/running.

    Args:
        input_total: Total number of input rows — the true denominator for percentages.
    """
    with _store_lock:
        job = _store.get(job_id)
        if job:
            job.status = "running"
            job.input_total = input_total
            job.started_at = datetime.utcnow()
            logger.info("Job %s started with %d input rows", job_id, input_total)


def _cleanup_expired() -> None:
    """Remove expired jobs from the store."""
    now = datetime.utcnow()
    expired_ids = []

    with _store_lock:
        for job_id, job in list(_store.items()):
            if job.expires_at < now:
                expired_ids.append(job_id)

        for job_id in expired_ids:
            _store.pop(job_id)

    if expired_ids:
        logger.info("Cleaned up %d expired jobs", len(expired_ids))
