"""
Verification API endpoints.

POST /api/v1/verify/start      — start a verification job
GET  /api/v1/verify/{job_id}/progress — poll job progress
GET  /api/v1/verify/{job_id}/results  — get full results
POST /api/v1/verify/{job_id}/cancel   — cancel a running job
"""
import logging
from fastapi import APIRouter, HTTPException, status

from app.schemas.verification import (
    StartVerificationRequest,
    JobProgressResponse,
    JobResultsResponse,
    StatusCounts,
    EmailResultRow,
)
from app.services.input_store import get_input
from app.services.job_store import create_job, get_job, cancel_job
from app.workers.verification_worker import start_verification_job

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/verify", tags=["verification"])


@router.post(
    "/start",
    response_model=JobProgressResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start a verification job",
)
async def start_job(request: StartVerificationRequest):
    """
    Start verifying the emails in a previously uploaded/pasted input.

    - Validates that the input exists.
    - Validates that the email column exists.
    - Submits the job to the background thread pool.
    - Returns the job_id for progress polling.
    """
    input_data = get_input(request.input_id)
    if not input_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"Input '{request.input_id}' not found. "
                "This usually means the server was restarted after upload — "
                "please re-upload your file and try again."
            ),
        )

    # Validate email column
    parsed = input_data["parsed_data"]
    columns = parsed["columns"]
    email_column = request.config.email_column

    if email_column not in columns:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Column '{email_column}' not found. Available columns: {columns}",
        )

    # Create job record
    job_id = create_job(request.input_id)

    # Start verification in background thread
    start_verification_job(
        job_id=job_id,
        input_id=request.input_id,
        email_column=email_column,
        check_dns=request.config.check_dns,
        exclude_disposable=request.config.exclude_disposable,
    )

    logger.info("Started job %s for input %s", job_id, request.input_id)

    # Return initial progress response — total comes from the parsed row count
    return JobProgressResponse(
        job_id=job_id,
        status="running",
        total=parsed["total_rows"],
        processed=0,
        counts=StatusCounts(),
    )


@router.get(
    "/{job_id}/progress",
    response_model=JobProgressResponse,
    summary="Poll job progress",
)
async def get_progress(job_id: str):
    """
    Poll the current progress of a verification job.

    Call this every 1–2 seconds to update the progress bar.
    """
    job = get_job(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job '{job_id}' not found or has expired",
        )

    return JobProgressResponse(
        job_id=job.job_id,
        status=job.status,
        total=job.input_total,     # authoritative denominator
        processed=job.processed,
        counts=StatusCounts(**{
            k: job.counts.get(k, 0)
            for k in ["valid", "invalid", "duplicate", "disposable", "unknown", "risky"]
        }),
        started_at=job.started_at,
        completed_at=job.completed_at,
        error=job.error,
    )


@router.get(
    "/{job_id}/results",
    response_model=JobResultsResponse,
    summary="Get full verification results",
)
async def get_results(job_id: str):
    """
    Retrieve full results for a completed job.

    Returns 409 if the job is still running or was cancelled.
    """
    job = get_job(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job '{job_id}' not found or has expired",
        )

    if job.status == "running":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Job is still running. Poll /progress and wait for 'completed'.",
        )

    if job.status == "failed":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Job failed: {job.error}",
        )

    if job.status == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Job was cancelled.",
        )

    return JobResultsResponse(
        job_id=job.job_id,
        total=job.input_total,     # authoritative denominator for percentages
        counts=StatusCounts(**{
            k: job.counts.get(k, 0)
            for k in ["valid", "invalid", "duplicate", "disposable", "unknown", "risky"]
        }),
        results=[
            EmailResultRow(
                email=r["email"],
                status=r["status"],
                reason=r["reason"],
                row_number=r["row_number"],
            )
            for r in job.results
        ],
        completed_at=job.completed_at,
    )


@router.post(
    "/{job_id}/cancel",
    status_code=status.HTTP_200_OK,
    summary="Cancel a running job",
)
async def cancel_verification(job_id: str):
    """
    Cancel a running verification job.

    Returns 404 if the job doesn't exist, 409 if already completed.
    """
    job = get_job(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job '{job_id}' not found",
        )

    if job.status not in ("running", "idle"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot cancel job with status '{job.status}'",
        )

    cancelled = cancel_job(job_id)
    if cancelled:
        return {"message": f"Job '{job_id}' cancelled successfully"}

    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Job could not be cancelled",
    )
