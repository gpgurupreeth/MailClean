"""
Schemas for verification jobs — start, progress, and results.
"""
from typing import Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class VerificationConfig(BaseModel):
    """Verification settings from the UI config panel."""
    exclude_disposable: bool = True
    check_dns: bool = True
    keep_unknown: bool = True
    email_column: str = "email"


class StartVerificationRequest(BaseModel):
    """Request to start a verification job."""
    input_id: str
    config: VerificationConfig = Field(default_factory=VerificationConfig)


class StatusCounts(BaseModel):
    """Counts for each email classification. Must sum to the job's input_total."""
    valid: int = 0
    invalid: int = 0
    duplicate: int = 0
    disposable: int = 0
    unknown: int = 0
    risky: int = 0

    @property
    def total(self) -> int:
        return self.valid + self.invalid + self.duplicate + self.disposable + self.unknown + self.risky


class JobProgressResponse(BaseModel):
    """Progress update for a running job."""
    job_id: str
    status: str          # idle | running | completed | failed | cancelled
    total: int
    processed: int
    counts: StatusCounts
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


class EmailResultRow(BaseModel):
    """Single verified email row."""
    email: str
    status: str
    reason: str
    row_number: int


class JobResultsResponse(BaseModel):
    """Full results for a completed job."""
    job_id: str
    total: int
    counts: StatusCounts
    results: List[EmailResultRow] = Field(default_factory=list)
    completed_at: Optional[datetime] = None
