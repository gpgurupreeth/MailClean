"""
Background cleanup worker.

Runs periodically to evict expired inputs and jobs from in-memory stores
and delete their associated temporary files.
"""
import asyncio
import logging
from app.config import settings
from app.services.input_store import _cleanup_expired as cleanup_inputs
from app.services.job_store import _cleanup_expired as cleanup_jobs

logger = logging.getLogger(__name__)

_cleanup_task: asyncio.Task | None = None


async def _run_cleanup_loop():
    """
    Infinite loop that calls cleanup functions every CLEANUP_INTERVAL_MINUTES.
    """
    interval_seconds = settings.CLEANUP_INTERVAL_MINUTES * 60
    logger.info(
        "Cleanup worker started — interval: %d minutes", settings.CLEANUP_INTERVAL_MINUTES
    )
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            cleanup_inputs()
            cleanup_jobs()
            logger.debug("Cleanup cycle complete")
        except Exception as exc:
            logger.error("Cleanup cycle failed: %s", exc)


def start_cleanup_worker():
    """Schedule the cleanup loop as a background asyncio task."""
    global _cleanup_task
    _cleanup_task = asyncio.create_task(_run_cleanup_loop())
    logger.info("Cleanup worker task created")


def stop_cleanup_worker():
    """Cancel the cleanup background task on shutdown."""
    global _cleanup_task
    if _cleanup_task and not _cleanup_task.done():
        _cleanup_task.cancel()
        logger.info("Cleanup worker task cancelled")
