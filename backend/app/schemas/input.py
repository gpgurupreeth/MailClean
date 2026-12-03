"""
Input and preview schemas for file upload and paste operations.
"""
from typing import List, Optional, Literal
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class ColumnInfo(BaseModel):
    """Information about a detected column in uploaded data."""
    name: str
    index: int
    sample_values: List[str] = Field(default_factory=list)
    is_email_column: bool = False


class PreviewRow(BaseModel):
    """A single row in the data preview."""
    row_number: int
    email: Optional[str] = None
    raw_data: dict = Field(default_factory=dict)


class InputMetadata(BaseModel):
    """Metadata about the uploaded or pasted input."""
    input_id: str
    source_type: Literal["file", "paste"]
    filename: Optional[str] = None
    file_size_bytes: Optional[int] = None
    total_rows: int
    detected_columns: List[ColumnInfo] = Field(default_factory=list)
    suggested_email_column: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime


class InputPreviewResponse(BaseModel):
    """Response containing preview data for uploaded input."""
    metadata: InputMetadata
    preview_rows: List[PreviewRow] = Field(default_factory=list)
    has_headers: bool = True


class UploadResponse(BaseModel):
    """Response after successful file upload."""
    input_id: str
    filename: str
    total_rows: int
    detected_columns: List[str] = Field(default_factory=list)
    suggested_email_column: Optional[str] = None
    message: str = "File uploaded successfully"


class PasteEmailsRequest(BaseModel):
    """Request body for pasting emails."""
    content: str = Field(..., min_length=1, max_length=1_000_000)
    
    @field_validator('content')
    @classmethod
    def validate_content(cls, v: str) -> str:
        """Ensure content is not just whitespace."""
        if not v.strip():
            raise ValueError("Content cannot be empty or whitespace only")
        return v


class PasteResponse(BaseModel):
    """Response after successful paste operation."""
    input_id: str
    total_emails: int
    preview_emails: List[str] = Field(default_factory=list)
    message: str = "Emails parsed successfully"
