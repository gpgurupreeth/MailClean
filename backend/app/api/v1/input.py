"""
Input API endpoints.

POST /api/v1/input/upload   — upload a CSV or XLSX file
POST /api/v1/input/paste    — paste raw email text
GET  /api/v1/input/{id}/preview — retrieve structured preview
DELETE /api/v1/input/{id}   — manually delete an input
"""
import logging
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.config import settings
from app.schemas.input import (
    InputPreviewResponse,
    InputMetadata,
    ColumnInfo,
    PreviewRow,
    PasteEmailsRequest,
    PasteResponse,
    UploadResponse,
)
from app.services.file_parser import (
    parse_csv,
    parse_xlsx,
    validate_file_extension_and_mime,
)
from app.services.input_store import (
    delete_input,
    get_input,
    save_pasted_emails,
    save_uploaded_file,
)
from app.services.paste_parser import parse_pasted_emails

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/input", tags=["input"])


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a CSV or XLSX file",
)
async def upload_file(
    file: UploadFile = File(...),
    email_column: Optional[str] = Form(default=None),
):
    """
    Accept a CSV or XLSX file, validate it, parse it, and return a preview handle.

    - Validates extension + MIME type.
    - Enforces MAX_FILE_SIZE_MB and MAX_RECORDS limits.
    - Auto-detects the email column unless `email_column` is specified.
    - Returns an `input_id` for subsequent /preview and /verify calls.
    """
    filename = file.filename or "upload.bin"
    content = await file.read()

    # Security: validate extension and MIME type
    is_valid, error_msg = validate_file_extension_and_mime(filename, content)
    if not is_valid:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=error_msg)

    # Parse based on extension
    ext = filename.rsplit(".", 1)[-1].lower()
    try:
        if ext == "csv":
            parsed = parse_csv(content, filename)
        elif ext in ("xlsx", "xls"):
            parsed = parse_xlsx(content, filename)
        else:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Unsupported extension: .{ext}",
            )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    # Override email column if caller specified one
    if email_column and email_column in parsed["columns"]:
        parsed["suggested_email_column"] = email_column

    input_id = save_uploaded_file(filename, content, parsed)
    logger.info("Uploaded %s → input_id=%s, rows=%d", filename, input_id, parsed["total_rows"])

    return UploadResponse(
        input_id=input_id,
        filename=filename,
        total_rows=parsed["total_rows"],
        detected_columns=parsed["columns"],
        suggested_email_column=parsed["suggested_email_column"],
    )


@router.post(
    "/paste",
    response_model=PasteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Parse pasted email list",
)
async def paste_emails(request: PasteEmailsRequest):
    """
    Accept a block of pasted text containing email addresses.

    - Splits on newlines, commas, and semicolons.
    - Deduplicates (case-insensitive) while preserving order.
    - Returns an `input_id` and a small preview.
    """
    emails = parse_pasted_emails(request.content)

    if not emails:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No email addresses found in the pasted content",
        )

    if len(emails) > settings.MAX_RECORDS:
        emails = emails[: settings.MAX_RECORDS]
        logger.warning("Pasted content exceeded MAX_RECORDS; truncated to %d", settings.MAX_RECORDS)

    input_id = save_pasted_emails(emails)
    logger.info("Pasted emails → input_id=%s, count=%d", input_id, len(emails))

    return PasteResponse(
        input_id=input_id,
        total_emails=len(emails),
        preview_emails=emails[:10],
    )


@router.get(
    "/{input_id}/preview",
    response_model=InputPreviewResponse,
    summary="Get structured preview for an input",
)
async def get_preview(input_id: str):
    """
    Retrieve structured preview data for a previously uploaded file or pasted email list.

    Returns the first 10 rows, column metadata, and suggested email column.
    """
    data = get_input(input_id)
    if data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Input '{input_id}' not found or has expired",
        )

    meta_dict = data["metadata"]
    parsed = data["parsed_data"]

    # Build ColumnInfo objects
    column_infos = [
        ColumnInfo(
            name=c["name"],
            index=c["index"],
            sample_values=c["sample_values"],
            is_email_column=c["is_email_column"],
        )
        for c in meta_dict["detected_columns"]
    ]

    metadata = InputMetadata(
        input_id=meta_dict["input_id"],
        source_type=meta_dict["source_type"],
        filename=meta_dict["filename"],
        file_size_bytes=meta_dict["file_size_bytes"],
        total_rows=meta_dict["total_rows"],
        detected_columns=column_infos,
        suggested_email_column=meta_dict["suggested_email_column"],
        created_at=meta_dict["created_at"],
        expires_at=meta_dict["expires_at"],
    )

    # Build PreviewRow objects
    preview_rows = [
        PreviewRow(
            row_number=i + 1,
            email=row.get(meta_dict["suggested_email_column"]) if meta_dict["suggested_email_column"] else None,
            raw_data=row,
        )
        for i, row in enumerate(parsed["preview_rows"])
    ]

    return InputPreviewResponse(
        metadata=metadata,
        preview_rows=preview_rows,
        has_headers=parsed["has_headers"],
    )


@router.delete(
    "/{input_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an input and free temp storage",
)
async def remove_input(input_id: str):
    """
    Explicitly delete an input and its associated temporary file.
    Inputs also expire automatically after JOB_EXPIRATION_MINUTES.
    """
    deleted = delete_input(input_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Input '{input_id}' not found",
        )
