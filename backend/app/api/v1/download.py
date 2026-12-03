"""
Download API endpoints.

GET /api/v1/download/{job_id}/clean.csv
GET /api/v1/download/{job_id}/clean.xlsx
GET /api/v1/download/{job_id}/excluded.csv
GET /api/v1/download/{job_id}/excluded.xlsx
GET /api/v1/download/{job_id}/all.csv
GET /api/v1/download/{job_id}/all.xlsx

Query params:
  - keep_unknown: bool (default true) — whether to include unknown/risky in clean
"""
import logging
from fastapi import APIRouter, HTTPException, Query, Response, status

from app.services.job_store import get_job
from app.services.download_generator import (
    generate_clean_csv,
    generate_excluded_csv,
    generate_all_csv,
    generate_clean_xlsx,
    generate_excluded_xlsx,
    generate_all_xlsx,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/download", tags=["download"])


def _get_completed_job_results(job_id: str):
    """
    Retrieve a completed job's results or raise HTTPException.
    """
    job = get_job(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job '{job_id}' not found or has expired",
        )
    
    if job.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Job is not completed (status: {job.status})",
        )
    
    return job.results


@router.get(
    "/{job_id}/clean.csv",
    summary="Download clean emails as CSV",
)
async def download_clean_csv(
    job_id: str,
    keep_unknown: bool = Query(default=True, description="Include unknown/risky in clean output"),
):
    """
    Download a CSV file containing only valid (and optionally unknown/risky) emails.
    
    One email per line, no headers.
    """
    results = _get_completed_job_results(job_id)
    csv_bytes = generate_clean_csv(results, keep_unknown)
    
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=clean_emails_{job_id[:8]}.csv"},
    )


@router.get(
    "/{job_id}/clean.xlsx",
    summary="Download clean emails as XLSX",
)
async def download_clean_xlsx(
    job_id: str,
    keep_unknown: bool = Query(default=True, description="Include unknown/risky in clean output"),
):
    """
    Download an XLSX file containing only valid (and optionally unknown/risky) emails.
    """
    results = _get_completed_job_results(job_id)
    xlsx_bytes = generate_clean_xlsx(results, keep_unknown)
    
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=clean_emails_{job_id[:8]}.xlsx"},
    )


@router.get(
    "/{job_id}/excluded.csv",
    summary="Download excluded emails as CSV",
)
async def download_excluded_csv(
    job_id: str,
    keep_unknown: bool = Query(default=True, description="Exclude unknown/risky from excluded output if false"),
):
    """
    Download a CSV file containing excluded emails (invalid, duplicate, disposable).
    
    Includes status and reason columns for transparency.
    """
    results = _get_completed_job_results(job_id)
    csv_bytes = generate_excluded_csv(results, keep_unknown)
    
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=excluded_emails_{job_id[:8]}.csv"},
    )


@router.get(
    "/{job_id}/excluded.xlsx",
    summary="Download excluded emails as XLSX",
)
async def download_excluded_xlsx(
    job_id: str,
    keep_unknown: bool = Query(default=True, description="Exclude unknown/risky from excluded output if false"),
):
    """
    Download an XLSX file containing excluded emails with status and reason.
    """
    results = _get_completed_job_results(job_id)
    xlsx_bytes = generate_excluded_xlsx(results, keep_unknown)
    
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=excluded_emails_{job_id[:8]}.xlsx"},
    )


@router.get(
    "/{job_id}/all.csv",
    summary="Download all results as CSV",
)
async def download_all_csv(job_id: str):
    """
    Download a CSV file containing all emails with their verification status and reason.
    """
    results = _get_completed_job_results(job_id)
    csv_bytes = generate_all_csv(results)
    
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=all_results_{job_id[:8]}.csv"},
    )


@router.get(
    "/{job_id}/all.xlsx",
    summary="Download all results as XLSX",
)
async def download_all_xlsx(job_id: str):
    """
    Download an XLSX file containing all emails with status and reason.
    """
    results = _get_completed_job_results(job_id)
    xlsx_bytes = generate_all_xlsx(results)
    
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=all_results_{job_id[:8]}.xlsx"},
    )
