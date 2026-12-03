"""
In-memory job store for verification jobs.

Tracks job status (running, completed, failed, cancelled), progress, and results.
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


@dataclass
class Job:
    """In-memory representation of a verification job."""
    job_id: str
    input_id: str
    status: str = "idle"  # idle | running | completed | failed | cancelled
    total: int = 0
    processed: int = 0
    counts: Dict[str, int] = field(default_factory=lambda: {
        "valid": 0, "invalid": 0, "duplicate": 0, "disposable": 0, "unknown": 0, "risky": 0
    })
    results: List[Dict[str, Any]] = field(default_factory=list)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(minutes=settings.JOB_EXPIRATION_MINUTES))


def create_job(input_id: str) -> str:
    """
    Create a new job and return its job_id.
    """
    _cleanup_expired()

    job_id = str(uuid.uuid4())
    job = Job(job_id=job_id, input_id=input_id)

    with _store_lock:
        _store[job_id] = job

    logger.info("Created job %s for input %s", job_id, input_id)
    return job_id


def get_job(job_id: str) -> Optional[Job]:
    """
    Retrieve a job by ID.

    Returns None if not found or expired.
    """
    _cleanup_expired()

    with _store_lock:
        return _store.get(job_id)


def update_job_progress(job_id: str, processed: int, counts: Dict[str, int]) -> None:
    """
    Update the progress and counts for a running job.
    """
    with _store_lock:
        job = _store.get(job_id)
        if job:
            job.processed = processed
            job.counts = counts


def complete_job(job_id: str, results: List[Dict[str, Any]], counts: Dict[str, int]) -> None:
    """
    Mark a job as completed and store final results.
    """
    with _store_lock:
        job = _store.get(job_id)
        if job:
            job.status = "completed"
            job.processed = job.total
            job.results = results
            job.counts = counts
            job.completed_at = datetime.utcnow()
            logger.info("Job %s completed with %d results", job_id, len(results))


def fail_job(job_id: str, error: str) -> None:
    """
    Mark a job as failed with an error message.
    """
    with _store_lock:
        job = _store.get(job_id)
        if job:
            job.status = "failed"
            job.error = error
            job.completed_at = datetime.utcnow()
            logger.error("Job %s failed: %s", job_id, error)


def cancel_job(job_id: str) -> bool:
    """
    Mark a job as cancelled.

    Returns True if the job was found and cancelled.
    """
    with _store_lock:
        job = _store.get(job_id)
        if job and job.status == "running":
            job.status = "cancelled"
            job.completed_at = datetime.utcnow()
            logger.info("Job %s cancelled", job_id)
            return True
        return False


def start_job(job_id: str, total: int) -> None:
    """
    Mark a job as started/running.
    """
    with _store_lock:
        job = _store.get(job_id)
        if job:
            job.status = "running"
            job.total = total
            job.started_at = datetime.utcnow()
            logger.info("Job %s started with %d emails to verify", job_id, total)


def _cleanup_expired() -> None:
    """
    Remove expired jobs from the store.
    """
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
