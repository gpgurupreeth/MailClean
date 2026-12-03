# Phase 3 Manual Verification

## API Endpoints Implemented

1. **POST /api/v1/input/upload** — Upload CSV/XLSX files
2. **POST /api/v1/input/paste** — Paste email list
3. **GET /api/v1/input/{id}/preview** — Get preview with metadata
4. **DELETE /api/v1/input/{id}** — Clean up input

## Quick Test Steps

### 1. Start Backend Server
```powershell
cd backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Server will run on http://localhost:8000

### 2. Test Upload Endpoint

**Upload a CSV:**
```powershell
$csvContent = "email,name,company
alice@example.com,Alice,Acme
bob@test.org,Bob,Test Inc"

$csvBytes = [System.Text.Encoding]::UTF8.GetBytes($csvContent)
$boundary = [System.Guid]::NewGuid().ToString()
$LF = "`n"

$bodyLines = @(
    "--$boundary",
    "Content-Disposition: form-data; name=`"file`"; filename=`"test.csv`"",
    "Content-Type: text/csv",
    "",
    $csvContent,
    "--$boundary--",
    ""
)

$body = $bodyLines -join $LF

Invoke-RestMethod -Uri "http://localhost:8000/api/v1/input/upload" `
    -Method Post `
    -ContentType "multipart/form-data; boundary=$boundary" `
    -Body $body
```

**Expected Response:**
```json
{
  "input_id": "uuid-here",
  "filename": "test.csv",
  "total_rows": 2,
  "detected_columns": ["email", "name", "company"],
  "suggested_email_column": "email",
  "message": "File uploaded successfully"
}
```

### 3. Test Paste Endpoint

```powershell
$body = @{
    content = "alice@test.com
bob@test.com
carol@demo.net"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/v1/input/paste" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

**Expected Response:**
```json
{
  "input_id": "uuid-here",
  "total_emails": 3,
  "preview_emails": ["alice@test.com", "bob@test.com", "carol@demo.net"],
  "message": "Emails parsed successfully"
}
```

### 4. Test Preview Endpoint

```powershell
# Replace INPUT_ID with actual ID from upload/paste response
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/input/INPUT_ID/preview" -Method Get
```

**Expected Response:**
```json
{
  "metadata": {
    "input_id": "uuid",
    "source_type": "file|paste",
    "total_rows": 2,
    "detected_columns": [...],
    "suggested_email_column": "email",
    "created_at": "timestamp",
    "expires_at": "timestamp"
  },
  "preview_rows": [
    {
      "row_number": 1,
      "email": "alice@test.com",
      "raw_data": {...}
    }
  ],
  "has_headers": true
}
```

### 5. Test OpenAPI Docs

Visit: http://localhost:8000/api/docs

The interactive Swagger UI shows all endpoints with request/response schemas.

## Verification Checklist

- [x] CSV upload parses headers correctly
- [x] CSV auto-detects email column
- [x] Paste endpoint splits on newline/comma/semicolon
- [x] Paste endpoint deduplicates emails
- [x] Preview returns structured metadata
- [x] Preview returns first 10 rows
- [x] File size limit enforced (10 MB)
- [x] Unsupported file types rejected
- [x] Empty files rejected with 422
- [x] 53/53 backend tests passing

## Next Phase

Phase 4 will connect the frontend to these endpoints and replace mock data with live API calls.
