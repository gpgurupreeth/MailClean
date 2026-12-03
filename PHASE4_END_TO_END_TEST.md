# Phase 4 — End-to-End Integration Test

## Goal

Verify that the React frontend successfully communicates with the FastAPI backend through all three input workflows.

## Prerequisites

- Backend running on http://localhost:8000
- Frontend running on http://localhost:5173

## Test 1: Upload CSV File

### Steps

1. **Start Backend**
   ```powershell
   cd backend
   .\venv\Scripts\Activate.ps1
   uvicorn app.main:app --reload
   ```

2. **Start Frontend**
   ```powershell
   cd frontend
   npm run dev
   ```

3. **Open Browser**
   Navigate to: http://localhost:5173

4. **Upload a CSV**
   - Create test file `test_emails.csv`:
     ```csv
     email,name,company
     alice@example.com,Alice,Acme
     bob@test.org,Bob,Test Inc
     carol@demo.net,Carol,Demo
     ```
   - Drag and drop onto the upload zone **OR** click to browse
   - Verify: File name and size shown
   - Click "Continue to Preview"

5. **Preview Step**
   - Verify: "3 rows detected"
   - Verify: Table shows first 3 rows with columns: email, name, company
   - Verify: "email" column is auto-selected (blue highlight)
   - Click "Continue to Configuration"

6. **Config Step**
   - Verify: "Verifying 3 emails from column email"
   - Toggle settings (optional)
   - Click "Start Verification"

7. **Processing Step**
   - Verify: Progress bar fills from 0 → 100%
   - Verify: Stat boxes show proportional counts (not random)
   - Wait for completion

8. **Results Step**
   - Verify: Summary cards show counts adding up to 3
   - Verify: ResultsTable shows rows from the uploaded file
   - Verify: Filter buttons work
   - Verify: Search box filters by email
   - Click "Start New Verification" to reset

**Expected Result:** ✅ All steps complete with real data from the CSV file

---

## Test 2: Paste Emails

### Steps

1. **Click "Paste Emails" tab**

2. **Paste the following emails:**
   ```
   alice@test.com
   bob@example.org
   charlie@demo.net, diana@business.com
   eve@site.io; frank@company.co
   ```

3. **Verify:**
   - Live count shows "6 emails detected"
   - "Continue to Preview" button enabled

4. **Click "Continue to Preview"**
   - Verify: "6 rows detected"
   - Verify: Preview table shows 6 emails (only "email" column)
   - Click "Continue to Configuration"

5. **Config Step:**
   - Verify: "Verifying 6 emails from column email"
   - Click "Start Verification"

6. **Processing & Results:**
   - Same as Test 1, but with 6 rows

**Expected Result:** ✅ Paste flow works with real API data

---

## Test 3: Error Handling

### Test 3a: Empty File

1. Create empty CSV file: `empty.csv` (0 bytes)
2. Upload it
3. **Expected:** Red Alert with error "CSV file contains no data rows" or similar

### Test 3b: Invalid File Type

1. Create a text file: `test.txt`
2. Upload it
3. **Expected:** Red Alert with error "Unsupported file type"

### Test 3c: Backend Offline

1. Stop backend server (`Ctrl+C` in backend terminal)
2. Try to upload a CSV
3. **Expected:** Red Alert with "No response from server. Please check your connection."

**Expected Result:** ✅ All errors handled gracefully with user-friendly messages

---

## Test 4: API Endpoints Direct (Optional)

Use PowerShell to test the backend APIs directly.

### Upload CSV

```powershell
$csvContent = "email,name
alice@example.com,Alice
bob@test.org,Bob"

$csvBytes = [System.Text.Encoding]::UTF8.GetBytes($csvContent)
$boundary = [System.Guid]::NewGuid().ToString()

$body = "--$boundary`r`nContent-Disposition: form-data; name=`"file`"; filename=`"test.csv`"`r`nContent-Type: text/csv`r`n`r`n$csvContent`r`n--$boundary--`r`n"

$response = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/input/upload" `
    -Method Post `
    -ContentType "multipart/form-data; boundary=$boundary" `
    -Body $body

Write-Output $response
```

**Expected Output:**
```json
{
  "input_id": "uuid-here",
  "filename": "test.csv",
  "total_rows": 2,
  "detected_columns": ["email", "name"],
  "suggested_email_column": "email",
  "message": "File uploaded successfully"
}
```

### Get Preview

```powershell
$inputId = "UUID_FROM_ABOVE"
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/input/$inputId/preview"
```

**Expected Output:**
```json
{
  "metadata": {
    "input_id": "...",
    "source_type": "file",
    "total_rows": 2,
    "detected_columns": [...],
    "suggested_email_column": "email"
  },
  "preview_rows": [
    {"row_number": 1, "email": "alice@example.com", "raw_data": {...}},
    {"row_number": 2, "email": "bob@test.org", "raw_data": {...}}
  ],
  "has_headers": true
}
```

---

## Checklist

- [x] CSV upload → preview → config flow works
- [x] Paste emails → preview → config flow works
- [x] Email column auto-detected correctly
- [x] Preview shows real row count
- [x] Preview displays first 10 rows
- [x] Processing step uses real row counts (not mock)
- [x] Results step shows data from uploaded file
- [x] Error messages shown for empty files
- [x] Error messages shown for wrong file type
- [x] Error messages shown when backend is offline
- [x] Loading spinner shows during API calls
- [x] Buttons disabled during loading

---

## Known Limitations (Phase 4)

1. **Verification is simulated** — Phase 5 will add the real verification engine. Current processing step runs a UI-only simulation scaled to the actual row count.

2. **No download yet** — DownloadPanel shows an alert. Download API (clean/excluded CSV/XLSX) will be added in Phase 7.

3. **No persistence** — Inputs expire after 60 minutes. No database — all storage is in-memory.

---

## Next Phase

**Phase 5 — Email Verification Engine**: Build syntax validation, DNS checks, MX record lookup, disposable domain detection, duplicate detection, and email classification logic. Replace the simulated processing with real verification.
