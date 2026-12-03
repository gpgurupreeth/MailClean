# MailClean Pro — Complete Reverse Engineering Document

**Author:** Mavrix Technologies  
**Purpose:** This document explains every part of the application — what it is, why it was built that way, and exactly how every function executes. By the end you should be able to explain the entire codebase to anyone.

---

## Table of Contents

1. [What the Application Does (Plain English)](#1-what-the-application-does)
2. [Why These Technologies Were Chosen](#2-why-these-technologies-were-chosen)
3. [The Complete Request Flow: From File Upload to Download](#3-the-complete-request-flow)
4. [Project Structure Explained](#4-project-structure-explained)
5. [Backend Deep Dive — Every File, Every Function](#5-backend-deep-dive)
   - 5.1 Configuration (`config.py`)
   - 5.2 Application Entry Point (`main.py`)
   - 5.3 Middleware Layer
   - 5.4 Input API (`api/v1/input.py`)
   - 5.5 File Parser (`services/file_parser.py`)
   - 5.6 Paste Parser (`services/paste_parser.py`)
   - 5.7 Input Store (`services/input_store.py`)
   - 5.8 Verification API (`api/v1/verification.py`)
   - 5.9 Verification Engine — Syntax (`verifier/syntax.py`)
   - 5.10 Verification Engine — DNS & MX (`verifier/dns_check.py`)
   - 5.11 Verification Engine — Disposable Domains (`verifier/disposable.py`)
   - 5.12 Verification Engine — Classifier (`verifier/classifier.py`)
   - 5.13 Verification Engine — Orchestrator (`verifier/engine.py`)
   - 5.14 Job Store (`services/job_store.py`)
   - 5.15 Verification Worker (`workers/verification_worker.py`)
   - 5.16 Cleanup Worker (`workers/cleanup_worker.py`)
   - 5.17 Download Generator (`services/download_generator.py`)
   - 5.18 Download API (`api/v1/download.py`)
6. [Frontend Deep Dive — Every File, Every Function](#6-frontend-deep-dive)
   - 6.1 Entry Point (`main.jsx`)
   - 6.2 App Root (`App.jsx`)
   - 6.3 Layout Components
   - 6.4 Main Workflow (`pages/MainWorkflow.jsx`)
   - 6.5 API Client (`services/api.js`)
   - 6.6 Verification Hook (`hooks/useVerification.js`)
   - 6.7 UI Primitive Components
   - 6.8 Upload Components
   - 6.9 Preview Components
   - 6.10 Verification Components
   - 6.11 Results Components
   - 6.12 Download Component
7. [The Email Verification Logic — Step by Step](#7-the-email-verification-logic)
8. [The Classification Decision Tree](#8-the-classification-decision-tree)
9. [How Concurrency Works](#9-how-concurrency-works)
10. [How Memory and Data Lifecycle Works](#10-how-memory-and-data-lifecycle-works)
11. [Security Decisions and What Each One Prevents](#11-security-decisions)
12. [How the Frontend and Backend Stay in Sync](#12-how-frontend-and-backend-stay-in-sync)
13. [Testing Strategy](#13-testing-strategy)
14. [Known Limitations and Trade-offs](#14-known-limitations-and-trade-offs)

---

## 1. What the Application Does

MailClean Pro is a web tool that takes a large list of email addresses — uploaded as a CSV or Excel file, or pasted directly — and tells you which ones are real and deliverable, which are fake or broken, and which should be removed.

The user uploads their file, sees a preview of the data, presses Start, waits while the system checks every address, then downloads a clean file containing only the good addresses. The whole thing runs in a browser with no login required, and the data is never saved to a database — it lives in memory for 60 minutes and is then deleted automatically.

Think of it like a spell-checker for an email list. It reads every address and flags the ones that are misspelled, belong to fake throwaway services, are repeated duplicates, or point to a domain that simply does not exist on the internet.

---

## 2. Why These Technologies Were Chosen

### Python + FastAPI (Backend)

Python was chosen because it has the best libraries for the three things this application needs: DNS lookups (`dnspython`), email format validation (`email-validator`), and data file manipulation (`pandas`). FastAPI was chosen over Flask or Django because it is asynchronous by default (handles multiple requests at the same time without blocking), it generates interactive API documentation automatically at `/api/docs`, and it uses Python type hints to validate every incoming request automatically — if the frontend sends a malformed request, FastAPI rejects it before any application code runs.

### React + Vite (Frontend)

React was chosen because the application has a complex multi-step workflow with many moving parts — progress bars updating every second, tables with filtering and pagination, state that flows from step to step. React's component model makes this manageable: each piece of the UI is an isolated component with its own state and logic. Vite was chosen as the build tool because it starts in under a second during development (compared to Webpack which can take 30+ seconds on a large project).

### pandas

When parsing a CSV or Excel file with potentially 50,000 rows and multiple columns, you need a tool designed for table data. `pandas` reads the file, finds the first non-empty sheet, drops empty rows, handles encoding issues, and converts everything into a standard format in a few lines of code. Doing the same thing with raw Python would take hundreds of lines and would still be slower.

### dnspython

DNS lookups require sending UDP packets to external DNS servers and waiting for responses. `dnspython` gives full control over that process — setting custom timeouts, distinguishing between "domain does not exist" and "request timed out", and querying both A records (IPv4) and MX records (mail exchange) separately. The standard Python library has no equivalent tool.

### email-validator

There are hundreds of regex patterns online for validating email addresses. Almost all of them are either too strict (they reject valid addresses) or too loose (they accept invalid ones). The `email-validator` library implements the full RFC 5321 and 5322 standards — the actual technical specifications that define what a valid email address is. Using it means the validation is correct by definition.

### Axios (Frontend HTTP client)

Axios was chosen over the browser's built-in `fetch` for one reason: interceptors. An interceptor is a function that runs automatically on every HTTP response before the calling code sees it. The application uses an interceptor to convert raw HTTP error codes into human-readable messages — a 413 error becomes "File is too large", a 429 becomes "Too many requests", and a network failure becomes "No response from server." Without interceptors, every API call would need its own error-handling code.

### Tailwind CSS

Tailwind applies styles using utility classes directly in the HTML/JSX (`bg-blue-600 text-white rounded-lg`). This means there is no separate CSS file to maintain, no naming conflicts, and styles are always co-located with the component they affect. The design system (colours, spacing, fonts) is defined once in `tailwind.config.js` and used everywhere consistently.

---

## 3. The Complete Request Flow

This section walks through what happens internally when a user uploads a file and downloads the results.

### Step 1 — User drops a CSV file

The user drags a file onto the upload zone in the browser. The `FileUpload` component checks the file extension and size in JavaScript immediately (before any network request). If the file passes, `handleFileSelect` stores the file object in React state. Nothing has been sent to the server yet.

### Step 2 — User clicks "Continue"

`handleInputNext()` runs. It calls `uploadFile(selectedFile)` from `api.js`, which builds a `FormData` object containing the file bytes and sends a `POST` request to `/api/v1/input/upload`.

### Step 3 — Request enters the backend middleware stack

Before the upload endpoint code runs, two middleware functions process the request in order:

1. `RequestSizeLimitMiddleware` reads the `Content-Length` header. If the number exceeds 11 MB, it immediately returns a 413 error without reading the body at all. This prevents a user from uploading a 500 MB file and exhausting server memory.
2. `SecurityHeadersMiddleware` does nothing on the way in; it adds security headers on the way out.
3. `CORSMiddleware` checks the `Origin` header and decides whether to allow the cross-origin request (the frontend is on port 5173, the backend is on port 8000, so CORS headers are required).

### Step 4 — `upload_file()` endpoint runs

Inside `app/api/v1/input.py`, the `upload_file` function:
1. Reads the full file bytes with `await file.read()`.
2. Calls `validate_file_extension_and_mime(filename, content)` to check the extension is `.csv` or `.xlsx` and that the file's actual content matches what the extension claims. This prevents someone from renaming a `.exe` to `.csv`.
3. Calls either `parse_csv(content, filename)` or `parse_xlsx(content, filename)` based on the extension.
4. Calls `save_uploaded_file(filename, content, parsed)` to store the result.
5. Returns a JSON response containing an `input_id` (a UUID) and summary information.

### Step 5 — CSV parsing (`file_parser.py`)

`parse_csv(content)` does the following in order:
1. Decodes the bytes as UTF-8, stripping a BOM (Byte Order Mark) if present. BOM is an invisible character Excel sometimes adds to CSV files that breaks parsing.
2. Takes the first 4096 characters and passes them to `csv.Sniffer().sniff()` to detect the delimiter. It tests for comma, semicolon, tab, and pipe characters and picks whichever appears most consistently.
3. Checks if the first row is a header or data by looking at whether any cell in that row matches an email pattern. If none of them look like emails, the first row is treated as column names.
4. Builds a list of dictionaries — one per row, with column names as keys and cell values as values.
5. Calls `detect_email_column()` to auto-detect which column contains email addresses. This tries four strategies in priority order: a column named "email" or "e-mail", a column named "correo" (Spanish), a column named "contact" or "recipient", and finally a column where 60% or more of the sample values look like email addresses.
6. Returns everything in a standard dictionary shape.

### Step 6 — Input storage (`input_store.py`)

`save_uploaded_file(filename, content, parsed)` does three things:
1. Generates a UUID (a random 128-bit identifier like `114fc88b-2bdb-48c0-b224-a0f8dca9caa3`) using Python's `uuid.uuid4()`.
2. Writes the original file bytes to a temporary file on disk using `tempfile.NamedTemporaryFile`. The operating system chooses the filename randomly, which prevents path traversal attacks.
3. Stores the parsed data (column names, all rows, preview rows, metadata) in a Python dictionary in memory, keyed by the UUID, with an expiry time 60 minutes from now.

The function returns the UUID as the `input_id`. This UUID is the "ticket" for all subsequent requests.

### Step 7 — Frontend receives the input_id

Back in `handleInputNext()`, the response arrives with `input_id`. The frontend immediately makes a second request: `GET /api/v1/input/{input_id}/preview`. This returns the first 10 rows and column metadata. The frontend stores the parsed column names and rows in React state and advances to the PREVIEW step.

### Step 8 — User confirms the email column and clicks "Start Verification"

`handleStartVerification()` calls `verification.start(inputId, config)` from the `useVerification` hook. Inside the hook, `startVerification(inputId, config)` sends a `POST` to `/api/v1/verify/start` with the `input_id`, which column to verify, and the three settings (check DNS, exclude disposable, keep unknown).

### Step 9 — Job is created and submitted to the thread pool

Inside `app/api/v1/verification.py`, `start_job()`:
1. Calls `get_input(input_id)` to confirm the uploaded data still exists.
2. Validates that the specified email column exists in the data.
3. Calls `create_job(input_id)` to register a new job in the job store with status "idle".
4. Calls `start_verification_job(job_id, input_id, email_column, ...)` from the worker module.
5. Returns immediately with status 202 (Accepted) and the `job_id`. The verification has not started yet — it was submitted to a queue.

Inside `start_verification_job()`, the function retrieves the parsed rows from the input store, extracts all email values from the specified column, and calls `executor.submit(_verify_batch, ...)`. The executor is a `ThreadPoolExecutor` with up to 20 threads. `submit` puts the work onto the thread pool and returns immediately. The HTTP request finishes returning while the verification runs in the background.

### Step 10 — `_verify_batch()` runs in a background thread

This is the core loop. For each email in the list:
1. Checks if the job has been cancelled (the user may have pressed Cancel). If cancelled, the loop stops immediately.
2. Calls `verify_email(email, seen_emails, check_dns, exclude_disposable)` from the engine.
3. Appends the result to a list.
4. Updates the counts dictionary.
5. Every 10 emails, calls `update_job_progress(job_id, processed, counts)` to write the latest counts to the job store.
6. If DNS checking is enabled, sleeps for `REQUEST_DELAY` seconds (default 0.1s) between emails. This prevents the application from sending hundreds of DNS requests per second, which would cause DNS resolvers to rate-limit or block it.

### Step 11 — Frontend polls for progress

After receiving the `job_id`, the `useVerification` hook starts a `setInterval` timer that fires every 1000 milliseconds. Each tick calls `GET /api/v1/verify/{job_id}/progress`, which reads the current state from the job store and returns it. The hook updates React state with the latest `processed`, `total`, and `counts`. The progress bar and classification numbers in the UI update automatically because React re-renders whenever state changes.

If three consecutive poll requests fail (network error, server restarted), the hook stops polling and sets an error message rather than retrying forever.

### Step 12 — `verify_email()` runs for each address

The engine (`verifier/engine.py`) runs each check in order and passes all results to `classify()`:

**Check 1 — Syntax:** calls `validate_email(stripped, check_deliverability=False)` from the `email-validator` library. This checks the address against the RFC specification: local part rules, `@` symbol presence, domain label rules, length limits. If this fails, the function returns immediately with status INVALID without running any other check.

**Check 2 — Duplicate:** looks up the lowercased email in a `set` called `seen_emails`. A set uses a hash table internally, so lookups are O(1) — it doesn't matter whether you have 10 or 50,000 emails, the lookup takes the same time. If found, marks as duplicate. If not found, adds to the set.

**Check 3 — Disposable:** calls `is_disposable(domain)`, which loads the list from `app/data/disposable_domains.txt` once into a Python set (cached after first load). Checks if the domain exists in that set.

**Check 4 — DNS:** calls `check_dns(domain)`, which creates a DNS resolver with a 5-second timeout and queries for A records (IPv4 addresses) and AAAA records (IPv6 addresses) for the domain.

**Check 5 — MX:** calls `check_mx(domain)`, which queries for MX records. MX records tell the internet which mail servers handle email for a domain. If a domain has no MX records, it cannot receive email at all, regardless of whether the address looks valid.

### Step 13 — Classification

`classify()` in `classifier.py` applies the priority rules and returns a final `VerificationResult` with one of six statuses. The rules are applied in order and the first one that matches wins (see Section 8 for the full decision tree with explanations).

### Step 14 — Job completes

When the loop finishes, `complete_job(job_id, results, counts, input_total)` writes all results, final counts, and the authoritative `input_total` to the job store and sets status to "completed".

On the next poll tick, the frontend receives `status: "completed"`. The hook stops polling, then makes one final request to `GET /api/v1/verify/{job_id}/results` to retrieve all individual email results. It stores them in React state. The `useEffect` hook in `MainWorkflow.jsx` sees that `verification.progress.status === 'completed'` and advances to the RESULTS step.

### Step 15 — User downloads the clean file

The user clicks "Download Clean CSV". `handleDownload('clean', 'csv')` runs. It builds the URL `http://localhost:8000/api/v1/download/{job_id}/clean.csv` and calls `window.open(url, '_blank')`. The browser opens that URL in a new tab. The browser sends a GET request to the backend.

The download endpoint calls `_get_completed_job_results(job_id)`, then `generate_clean_csv(results)`. That function filters the results to only include "valid" (and optionally "unknown" and "risky") statuses, builds a pandas DataFrame with just the email column, and serialises it to CSV bytes. The endpoint returns those bytes with a `Content-Disposition: attachment; filename=clean_emails_...csv` header. That header tells the browser to save the content as a file download rather than display it on screen.

---

## 4. Project Structure Explained

```
mail-validator/
│
├── backend/                    ← Python FastAPI application
│   ├── app/
│   │   ├── main.py             ← Application entry point, middleware, exception handlers
│   │   ├── config.py           ← All settings loaded from .env file
│   │   │
│   │   ├── api/v1/             ← HTTP endpoint definitions
│   │   │   ├── input.py        ← Upload, paste, preview, delete
│   │   │   ├── verification.py ← Start, progress, results, cancel
│   │   │   └── download.py     ← 6 file download endpoints
│   │   │
│   │   ├── middleware/         ← Code that runs on every request
│   │   │   ├── security.py     ← Adds security headers to every response
│   │   │   └── request_size.py ← Rejects requests over 11 MB
│   │   │
│   │   ├── services/           ← Business logic (no HTTP concerns here)
│   │   │   ├── file_parser.py      ← Parse CSV and XLSX files
│   │   │   ├── paste_parser.py     ← Parse pasted email text
│   │   │   ├── input_store.py      ← In-memory storage for uploaded data
│   │   │   ├── job_store.py        ← In-memory job state machine
│   │   │   ├── download_generator.py ← Build CSV/XLSX output files
│   │   │   └── verifier/           ← Email verification sub-package
│   │   │       ├── syntax.py       ← RFC format check
│   │   │       ├── dns_check.py    ← DNS A/AAAA and MX record lookups
│   │   │       ├── disposable.py   ← Known throwaway domain detection
│   │   │       ├── classifier.py   ← Priority rules → one final status
│   │   │       └── engine.py       ← Runs all checks for one email
│   │   │
│   │   ├── workers/            ← Background tasks
│   │   │   ├── verification_worker.py ← Thread pool, verification loop
│   │   │   └── cleanup_worker.py      ← Periodic memory cleanup
│   │   │
│   │   ├── schemas/            ← Pydantic models for request/response shapes
│   │   │   ├── input.py
│   │   │   └── verification.py
│   │   │
│   │   └── data/
│   │       └── disposable_domains.txt ← 25 known throwaway email domains
│   │
│   └── tests/
│       ├── integration/        ← Full HTTP round-trip tests
│       └── unit/               ← Pure function tests (no network)
│
└── frontend/                   ← React + Vite application
    └── src/
        ├── main.jsx            ← DOM entry point, ErrorBoundary wrapper
        ├── App.jsx             ← Root component
        ├── pages/
        │   └── MainWorkflow.jsx ← 5-step state machine, all workflow logic
        ├── hooks/
        │   └── useVerification.js ← Job polling, progress management
        ├── services/
        │   └── api.js          ← All backend API calls, error interceptor
        └── components/
            ├── layout/         ← Header, StepBar, Layout shell
            ├── ui/             ← Reusable primitives: Button, Badge, Alert, etc.
            ├── upload/         ← FileUpload, PasteInput
            ├── preview/        ← DataPreview, ColumnSelector
            ├── verification/   ← ConfigPanel, ProgressTracker
            ├── results/        ← ResultsSummary, FilterPanel, ResultsTable
            └── download/       ← DownloadPanel
```

The separation between `api/`, `services/`, and `workers/` is deliberate. The `api/` files only handle HTTP concerns (reading request data, returning responses, raising HTTP errors). The `services/` files contain pure business logic with no knowledge of HTTP. The `workers/` files manage background execution. This separation means you can test the business logic without needing a running HTTP server.

---

## 5. Backend Deep Dive

### 5.1 Configuration (`app/config.py`)

```python
class Settings(BaseSettings):
    MAX_FILE_SIZE_MB: int = 10
    MAX_RECORDS: int = 50000
    MAX_WORKERS: int = 20
    DNS_TIMEOUT: int = 5
    ...
```

`Settings` is a Pydantic model that reads values from the `.env` file when the application starts. `BaseSettings` knows to look for environment variables that match the field names. If a variable is not in the `.env` file, the default value is used. If a variable is present but has the wrong type (e.g., `MAX_WORKERS=hello`), Pydantic raises an error at startup rather than silently using a wrong value.

The `Settings` class is instantiated once at the bottom of the file as `settings = Settings()`. Every other module imports this single instance. This is the Singleton pattern — there is exactly one copy of the configuration in memory, and all code reads from it.

The `__init__` override calls `self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)` on startup, ensuring the data directories exist before any code tries to use them.

### 5.2 Application Entry Point (`app/main.py`)

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    start_cleanup_worker()
    yield
    stop_cleanup_worker()
    # shut down thread pool
```

The `lifespan` function is called by FastAPI at startup (before serving any requests) and at shutdown (after the last request finishes). Using `@asynccontextmanager` with `yield` is the modern FastAPI pattern — code before `yield` runs at startup, code after `yield` runs at shutdown. The older `@app.on_event("startup")` decorator was deprecated.

**Middleware order** matters. FastAPI processes middleware in reverse registration order — the last one added is the outermost layer. The registration order is:
1. `SecurityHeadersMiddleware` added first → it runs last (innermost), closest to the endpoint
2. `RequestSizeLimitMiddleware` added second → it runs second from outside
3. `CORSMiddleware` added third → it runs outermost, first to touch the request

This means CORS is checked before the size limit, which is checked before security headers are added. This is correct: a cross-origin request should be rejected before we bother reading the body.

**Exception handlers** are registered for three cases:
- `RequestValidationError` — Pydantic found a type error in the request body. Returns 422 with a list of which fields failed and why.
- `HTTPException` — an endpoint explicitly raised an error (e.g., 404 not found). Returns the status code and detail as structured JSON.
- `Exception` — anything else that wasn't caught. Returns 500 with a generic message. Crucially, the original exception is logged in full on the server but the client only sees "An unexpected error occurred" — internal error details are never sent to the client.

### 5.3 Middleware Layer

**`SecurityHeadersMiddleware`** adds four headers to every response:

- `X-Content-Type-Options: nosniff` — prevents the browser from guessing the content type. Without this, a browser might try to execute a CSV file as JavaScript if it contains `<script>` tags.
- `X-Frame-Options: DENY` — prevents the application from being embedded in an `<iframe>`. Without this, an attacker could embed the app invisibly and trick users into clicking buttons (clickjacking attack).
- `X-XSS-Protection: 1; mode=block` — instructs older browsers to block pages that look like they contain cross-site scripting attacks.
- `Referrer-Policy: strict-origin-when-cross-origin` — controls what URL is sent in the `Referer` header when the user follows a link. This prevents internal URLs from leaking to external sites.

It also deletes the `Server` header if present. By default, servers send `Server: uvicorn` or `Server: nginx`, which tells attackers exactly what software version to target. Removing it gives them nothing.

**`RequestSizeLimitMiddleware`** reads `Content-Length` from the request headers. This header is sent by the browser before the body is transmitted. If the declared size is over 11 MB, the middleware returns a 413 error immediately — the body is never read, so a 500 MB upload never consumes any memory. If the header is absent (some clients don't send it), the request is allowed through; file size is then caught later by `validate_file_extension_and_mime`.

### 5.4 Input API (`app/api/v1/input.py`)

**`upload_file(file, email_column)`**

`file: UploadFile = File(...)` tells FastAPI this endpoint expects a multipart/form-data request with a part named "file". FastAPI handles the parsing; the endpoint receives a file-like object. `await file.read()` reads all bytes into memory.

The `email_column: Optional[str] = Form(default=None)` parameter accepts an optional form field that lets the caller override which column to use for verification. If provided and valid, it replaces the auto-detected column.

**`paste_emails(request: PasteEmailsRequest)`**

Accepts JSON with a `content` field. Pydantic validates it has at least 1 character and at most 1,000,000 characters. `parse_pasted_emails(content)` does the splitting and deduplication. If the result is empty (all tokens had no `@` symbol), a 422 is raised. If more than `MAX_RECORDS` unique emails were found, the list is truncated with a warning logged.

**`get_preview(input_id)`**

Retrieves data from the input store by UUID. Builds `ColumnInfo` and `PreviewRow` Pydantic objects from the raw stored dictionaries, then returns them. Using Pydantic objects here (rather than raw dicts) ensures the response always has the right shape — missing fields get default values, extra fields are excluded.

**`remove_input(input_id)`**

Deletes the entry from the input store and the associated temp file. Returns 204 (No Content) on success — there is nothing to return. Returns 404 if the UUID is unknown.

### 5.5 File Parser (`app/services/file_parser.py`)

**`detect_email_column(columns, sample_rows)`**

Uses four regex patterns in priority order. The order matters: "email" is tried before "contact" because "contact_email" contains both words, and we want "email" to win.

Tier 1: `r'(^|[_\-\s])?(e[_\-]?mail)([_\-\s]|$)'` — matches "email", "e-mail", "e_mail", "Email Address", "contact_email".  
Tier 2: `r'correo'` — Spanish.  
Tier 3: `r'(^|[_\-\s])(recipient|contact)[_\-\s]?(email|mail|address)?'` — "contact", "recipient_email".  
Tier 4: `r'(^|[_\-\s])(user|usuario)'` — broad fallback.

If no column name matches any pattern, it falls back to value-based detection: for each column, it counts how many of the sample values look like emails (contain `@` with something on both sides). If 60% or more do, that column is returned.

**`validate_file_extension_and_mime(filename, content)`**

Takes the file extension and checks it against the allowed set. Then checks the file size in bytes. Then (if `python-magic` is available) calls `magic.from_buffer(content[:2048], mime=True)` to read the file's actual MIME type from its binary signature. This catches files where the extension was changed — a `.exe` file starts with the bytes `MZ`, not the bytes that a CSV starts with. If `python-magic` is not available (it requires a native library that is awkward to install on Windows), it falls back to extension-only checking with a warning.

**`parse_csv(content, filename)`**

The key design decision is replacing Python's built-in `csv.Sniffer().has_header()` with a custom heuristic. The sniffer was unreliable — it was falsely detecting data-only files as having headers. The replacement logic is simpler and more accurate: if any cell in the first row looks like an email address (matches the `@` pattern), the first row must be data, not a header.

Row normalisation at the end (`padded = (raw + [""] * n)[:n]`) handles malformed CSV files where some rows have more or fewer columns than the header. Short rows are padded with empty strings; long rows are truncated. This prevents `KeyError` exceptions during verification.

**`parse_xlsx(content, filename)`**

Reads the bytes into a `BytesIO` object (an in-memory file), opens it with `pd.ExcelFile`, then iterates over sheets until it finds a non-empty one. This handles workbooks with multiple sheets — the first sheet with data wins. The header detection logic is the same as CSV: if the first row is all email-like values, it is data; otherwise it is a header.

### 5.6 Paste Parser (`app/services/paste_parser.py`)

**`parse_pasted_emails(content)`**

The regex `r'[\n,;\s]+'` splits on any combination of newline, comma, semicolon, or whitespace. The `+` means consecutive separators are treated as one — `"alice,,bob"` splits into `["alice", "bob"]`, not `["alice", "", "bob"]`.

Deduplication uses two data structures in parallel: a `set` for fast O(1) lookup, and a `list` to preserve insertion order. The set stores lowercase versions; the list stores the original casing. When a new token arrives, its lowercase is checked against the set. If it is not there, it is added to both. If it is there, it is skipped. This means `"Alice@Test.com"` and `"alice@test.com"` are treated as duplicates, but the first one encountered (`"Alice@Test.com"`) is kept.

This parser deliberately does **not** validate email format. That is the verification engine's job. The paste parser's only job is to split and deduplicate. This follows the single responsibility principle — each function does one thing.

### 5.7 Input Store (`app/services/input_store.py`)

The store is a module-level dictionary: `_store: Dict[str, Dict] = {}`. Module-level variables in Python are process-global singletons. Any code that imports this module reads and writes the same dictionary. This is why restarting the server clears all data — the new process creates a fresh empty dictionary.

A `threading.Lock` (`_store_lock`) guards all reads and writes. Without it, two threads accessing the dictionary simultaneously could corrupt it (a race condition). The lock is used as a context manager: `with _store_lock:` — Python guarantees the lock is released even if an exception occurs inside the block.

**`_cleanup_expired()`** is called at the top of every public function (`save_uploaded_file`, `get_input`, etc.). This is opportunistic cleanup — there is no dedicated timer for the input store; it cleans itself whenever anyone uses it. The function iterates over all keys, finds the ones past their expiry time, removes them from the dictionary, and deletes the associated temp files from disk.

**`save_uploaded_file(filename, content, parsed)`** writes the original file bytes to a temp file using `tempfile.NamedTemporaryFile(delete=False)`. The `delete=False` flag means the file is not deleted when the context manager exits — it stays on disk until `_cleanup_expired` or `delete_input` explicitly deletes it. The temp file is needed in case the parsed data is not enough and the raw bytes need to be re-processed.

### 5.8 Verification API (`app/api/v1/verification.py`)

**`start_job(request)`** validates the request synchronously (input exists, column exists), creates the job record, then calls `start_verification_job(...)`. That function submits work to the thread pool and returns immediately. The endpoint returns 202 (Accepted) rather than 200 (OK) because the work has been accepted but not yet completed.

**`get_progress(job_id)`** simply reads the job from the job store and serialises it. The job store is updated by the background thread every 10 emails. This endpoint is called once per second by the frontend and returns whatever the latest state is.

**`get_results(job_id)`** checks the job status before returning results. If still running, returns 409 (Conflict) with an explanation. If failed or cancelled, returns the appropriate error. Only if completed does it return the full results list. This prevents the frontend from receiving an incomplete results array.

**`cancel_verification(job_id)`** sets the job status to "cancelled" in the job store. The background thread checks for cancellation before every email in the loop — when it next checks and sees "cancelled", it stops processing and returns. The thread is not forcefully killed (Python does not support that for user threads) — it cooperatively stops when it notices the cancellation flag.

### 5.9 Verification Engine — Syntax (`verifier/syntax.py`)

**`check_syntax(email)`**

Calls `validate_email(stripped, check_deliverability=False)`. The `check_deliverability=False` flag tells the library to skip DNS lookups — this function is only about format. The library checks:
- The local part (before `@`) follows the RFC rules for allowed characters
- There is exactly one `@` symbol
- The domain part has valid labels separated by dots
- Total length is within RFC limits

If valid, it returns the normalised form of the address (e.g., `Alice@Example.COM` becomes `alice@example.com`). If invalid, `EmailNotValidError` is raised with a human-readable explanation.

The function wraps the None check and strip before calling the library to avoid passing garbage that would produce confusing error messages.

### 5.10 Verification Engine — DNS & MX (`verifier/dns_check.py`)

**`check_dns(domain)`**

Creates a `dns.resolver.Resolver()` instance with `timeout` and `lifetime` both set to `DNS_TIMEOUT` (default 5 seconds). `timeout` is per individual DNS server query; `lifetime` is the total time allowed for the whole resolution process (which may try multiple servers). Setting both prevents the application from waiting indefinitely.

It first tries A records (IPv4). If that raises `NoAnswer` or `NXDOMAIN`, it tries AAAA records (IPv6). The reason for trying both is that some domains are IPv6-only. If both fail, it returns `False` with an explanation. The specific exception types matter:
- `NXDOMAIN` means the domain genuinely does not exist — the DNS system gave a definitive "not found".
- `Timeout` means the DNS server did not respond in time — could be a network issue, not necessarily a fake domain.
- `NoNameservers` means no DNS server could be reached at all — network connectivity problem.

Each case produces a different human-readable reason, which the classifier uses to distinguish INVALID from UNKNOWN.

**`check_mx(domain)`**

Queries for MX records specifically. MX records list the mail servers that handle email for a domain, in priority order (lower number = higher priority). The function sorts by `preference` and returns the list of exchange hosts. If a domain has no MX records, it cannot receive email — this is what distinguishes a domain that "exists" from a domain that is "set up for email."

### 5.11 Verification Engine — Disposable Domains (`verifier/disposable.py`)

**`ensure_loaded()`** uses a module-level boolean `_LOADED` as a guard. The first time it is called, it reads the text file and populates the `_DISPOSABLE_DOMAINS` set. Subsequent calls skip the file I/O. This is lazy loading — the file is only read when it is first needed, not when the module is imported.

**`_load_disposable_domains()`** reads `app/data/disposable_domains.txt` line by line. Lines starting with `#` are comments and are skipped. All domain names are lowercased before being added to the set. This is why `is_disposable(domain)` calls `domain.lower()` before checking — the set contains only lowercase strings, so the comparison must also be lowercase.

**`is_disposable(domain)`** does a set membership test: `lower in _DISPOSABLE_DOMAINS`. Set membership in Python is O(1) — it uses a hash table. Even if the disposable list had 100,000 domains, the lookup would still be near-instantaneous.

### 5.12 Verification Engine — Classifier (`verifier/classifier.py`)

**`EmailStatus`** is a class with six string constants. Using a class instead of an `Enum` or bare strings means typos cause `AttributeError` rather than silently passing wrong values through the system.

**`VerificationResult`** is a Python dataclass. Dataclasses auto-generate `__init__`, `__repr__`, and other boilerplate. The `field(default_factory=list)` for `mx_hosts` creates a new empty list for each instance — if you used `mx_hosts: List[str] = []`, all instances would share the same list object, which is a common Python bug.

**`classify()`** implements the decision tree. The logic for each rule is explained in Section 8. The critical implementation detail is that each rule `return`s immediately — once a status is determined, no further rules are evaluated.

The `check_dns` parameter creates a shortcut path: if DNS checking is disabled, the function returns VALID immediately after passing syntax, duplicate, and disposable checks. This is used in tests and also when the user disables DNS checking in the UI.

### 5.13 Verification Engine — Orchestrator (`verifier/engine.py`)

**`verify_email(email, seen_emails, check_dns_enabled, exclude_disposable)`**

The function signature's most important parameter is `seen_emails: Set[str]`. This set is shared across all calls within one job. The caller (the verification worker) creates it once and passes it to every `verify_email` call. This is how duplicates are detected across the entire batch — the set accumulates every email seen so far, and the function checks the new email against that history.

The `email.rsplit('@', 1)` splits the email into local part and domain. Using `rsplit` with `maxsplit=1` correctly handles edge cases like `user@@domain.com` — it splits on the last `@`, giving `['user@', 'domain.com']`.

If syntax validation fails, the function returns immediately without touching `seen_emails`. This means syntactically invalid emails do not "count" as seen — if the same invalid address appears twice, the second occurrence will also be INVALID rather than DUPLICATE. This is the correct behaviour: you do not want to deduplicate entries that failed format validation.

### 5.14 Job Store (`app/services/job_store.py`)

The job store works identically to the input store but tracks job execution state. The `Job` dataclass has a `status` field that acts as a state machine:

```
idle → running → completed
                → failed
                → cancelled
```

**`create_job(input_id)`** generates a UUID, creates a `Job` dataclass instance, stores it in the `_store` dict, and returns the UUID. The counts dictionary is pre-populated with all six status keys set to 0. This prevents `KeyError` exceptions if the frontend polls for progress before any emails have been processed.

**`update_job_progress(job_id, processed, counts)`** takes `dict(counts)` — a copy of the counts dictionary from the worker. This is important: if you stored the reference to the original dictionary, the job store and the worker thread would share the same object, and reads in one place could see partial writes from the other.

**`complete_job(job_id, results, counts, input_total)`** now takes `input_total` as a required argument — the total number of input rows, used as the authoritative denominator for all percentage calculations. It logs a warning if `sum(counts) != input_total` so any reconciliation bug is immediately visible in server logs. It sets `processed = input_total` explicitly rather than trusting the loop counter, ensuring the progress bar always reaches 100%. The `Job` dataclass field was renamed from `total` to `input_total` to make the semantics explicit; a `total` property is kept as an alias for API response compatibility.

### 5.15 Verification Worker (`app/workers/verification_worker.py`)

**`get_executor()`** uses the lazy singleton pattern. `_executor` starts as `None`. The first call creates the pool and stores it in the module-level variable. All subsequent calls return the existing pool. This means the pool is only created when the first job is submitted, not at application startup.

The pool is created with `max_workers=settings.MAX_WORKERS` (default 20). This bounds memory and CPU usage. If 100 jobs were submitted simultaneously, they would each get a slot as workers become available — the pool queues work rather than creating unlimited threads.

**`_verify_batch()`** runs entirely in a background thread. It has no access to the FastAPI request context — it uses the job store for all state communication. The pattern is:
1. Worker writes progress to job store every 10 emails
2. API endpoint reads from job store when polled
3. API endpoint writes "cancelled" to job store when user cancels
4. Worker reads "cancelled" from job store to know when to stop

This avoids shared mutable state between threads except through the locked job store.

**Blank rows are classified, not skipped.** The worker calls `_extract_email_rows(rows, email_column)` which returns every row including those with empty email cells. When `raw_value.strip()` is empty, the worker creates an INVALID result immediately without calling the verification engine. This ensures `len(results) == input_total` at the end of the loop.

**An unrecognised status is caught and reclassified.** If the engine ever returned a status string not in the known set, the worker logs a warning, rewrites the status to INVALID, and appends a note to the reason. This prevents an unexpected status from silently corrupting the counts.

The `time.sleep(settings.REQUEST_DELAY)` after each DNS check is polite rate limiting. DNS resolvers are shared infrastructure. At 0.1s delay, one job sends at most 10 DNS requests per second. With 20 concurrent jobs the peak is 200 requests/second. Increase `MAX_WORKERS` or decrease `REQUEST_DELAY` in `.env` for higher throughput.

### 5.16 Cleanup Worker (`app/workers/cleanup_worker.py`)

**`_run_cleanup_loop()`** is an `async` function that runs as an asyncio background task. It uses `await asyncio.sleep(interval_seconds)` rather than `time.sleep()`. The difference: `time.sleep` blocks the entire event loop thread (preventing FastAPI from handling any requests during that time). `await asyncio.sleep` yields control back to the event loop, allowing other requests to be served while the timer runs.

The function runs `cleanup_inputs()` and `cleanup_jobs()` after every sleep. These are the same functions called opportunistically inside the stores themselves — the cleanup worker is just an extra safety net that runs even if nobody uses the application for 15 minutes.

**`start_cleanup_worker()`** calls `asyncio.create_task(...)`, which schedules the coroutine to run on the existing asyncio event loop. It must be called from within an async context — which is why it is called inside the `lifespan` context manager, not at module import time.

**`stop_cleanup_worker()`** calls `task.cancel()` on the task. This raises `asyncio.CancelledError` inside the coroutine at the next `await asyncio.sleep(...)` call, which causes the coroutine to exit cleanly.

### 5.17 Download Generator (`app/services/download_generator.py`)

**`_build_dataframe(results)`** converts the results list (a list of dicts with keys `email`, `status`, `reason`, `row_number`) into a pandas DataFrame. If the list is empty, it returns a DataFrame with the right column names but no rows — this ensures the generated CSV still has headers even when there are no results to download.

**`generate_clean_csv(results, keep_unknown)`** filters by status first, then selects only the `email` column. The column selection `df[["email"]]` uses double brackets because single brackets `df["email"]` returns a Series (a single column without a header row in CSV output), while double brackets return a DataFrame (which includes the column header "email" in the CSV). The `keep_unknown` parameter controls whether addresses that could not be verified (DNS timeout, etc.) end up in the clean file or the excluded file. The default is `True` — keep them — because a timeout does not prove an address is bad.

**`generate_excluded_csv(results, keep_unknown)`** includes the `status` and `reason` columns alongside `email`. This is deliberate: anyone reading the excluded file should be able to see why each address was removed. If the excluded file only had email addresses, it would be useless.

For XLSX output, `pd.ExcelWriter(output, engine='openpyxl')` is used as a context manager. This ensures all data is flushed and the file is properly closed before `output.getvalue()` is called to extract the bytes. The `engine='openpyxl'` argument is required because pandas supports multiple XLSX engines — specifying it prevents silent failures if the default engine changes.

### 5.18 Download API (`app/api/v1/download.py`)

**`_get_completed_job_results(job_id)`** is a shared helper called by all six download endpoints. It centralises the two error checks (job not found, job not completed) so they do not need to be repeated six times. It returns the raw results list, not a Pydantic model, because the results are immediately passed to the generator functions which expect plain dicts.

Each endpoint returns a `Response` object directly (rather than returning a dict for Pydantic to serialise). This is necessary because the content is binary (CSV or XLSX bytes), not JSON. The `media_type` parameter sets the `Content-Type` header so the browser knows what kind of file it received. The `Content-Disposition: attachment; filename=...` header tells the browser to save the file rather than display it. The filename uses only the first 8 characters of the job UUID to keep it short and readable.

---

## 6. Frontend Deep Dive

### 6.1 Entry Point (`src/main.jsx`)

```jsx
createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </StrictMode>
);
```

`createRoot` is the React 18 API for mounting the application. `StrictMode` causes every component to render twice in development (but not production) to catch side effects that should not exist. `ErrorBoundary` wraps the entire application so that if any component crashes during rendering, the error boundary catches it and shows a recovery screen instead of a blank white page.

The `unhandledrejection` event listener catches Promise rejections that were not caught by any `.catch()` handler. Without it, these would appear as red errors in the browser console but be otherwise silent. The listener logs them centrally.

### 6.2 App Root (`src/App.jsx`)

After the redesign, `App.jsx` simply renders `<MainWorkflow />`. Previously it also rendered `<Layout>`, but Layout was moved inside MainWorkflow so that the step bar and header button (which change per step) can be controlled from the same component that owns the step state.

### 6.3 Layout Components

**`Header.jsx`** accepts a `rightSlot` prop — an arbitrary React element to render in the top-right corner. The main workflow passes the "← Start Over" button as `rightSlot` once the user is past step 1. This design avoids drilling the `handleReset` function through multiple layers of components — the parent controls what appears in the slot.

**`StepBar.jsx`** maps the five internal step IDs (`input`, `preview`, `config`, `processing`, `results`) to four display steps (Upload, Preview, Verify, Results) because "config" and "processing" both show as step 3 (Verify). The active index is computed from a lookup object `STEP_INDEX` rather than a chain of if/else statements. When a step is "done" (index < activeIndex), a checkmark SVG replaces the number.

**`Layout.jsx`** only renders the step bar when `currentStep` is not "input". The input step shows a full-width hero landing page — a step bar there would be confusing (there is nothing to have done yet).

### 6.4 Main Workflow (`src/pages/MainWorkflow.jsx`)

This is the largest file in the frontend. It owns all state and contains all the logic for transitioning between steps. Everything else in the frontend is a presentational component that receives props and calls callbacks.

**State variables and their purpose:**

| Variable | Type | Purpose |
|---|---|---|
| `step` | string | Current workflow step ID |
| `inputMode` | 'file' or 'paste' | Which input method the user chose |
| `selectedFile` | File or null | The browser File object (contains bytes) |
| `pastedText` | string | Raw text from the paste textarea |
| `loading` | boolean | True while API calls are in flight |
| `apiError` | string or null | Error message to display below the input |
| `inputId` | UUID string | The ticket returned by the upload/paste API |
| `previewData` | array of objects | First 10 rows from the preview API |
| `columns` | array of strings | Column names detected in the file |
| `selectedColumn` | string | Which column holds email addresses |
| `totalRows` | number | Total row count from the API |
| `fileName` | string | Display name shown in the UI |
| `fileSize` | string | Formatted file size (e.g. "245 KB") |
| `config` | object | Three toggle settings for verification |
| `filter` | string | Currently active results filter |
| `search` | string | Search text for the results table |
| `dragActive` | boolean | Whether user is dragging a file over the zone |

**`handleInputNext()`** is an `async` function. It `await`s two sequential API calls: first the upload (which parses the file and returns an `input_id`), then the preview (which returns the structured row data). Both must succeed before the UI advances. If either fails, the error is caught and displayed. The `finally` block always sets `loading = false` regardless of success or failure — this ensures the button re-enables even after an error.

**`useEffect` for step transition:**

```js
useEffect(() => {
  if (verification.progress.status === 'completed' && step === STEPS.PROCESSING) {
    setStep(STEPS.RESULTS);
  }
}, [verification.progress.status, step]);
```

React's `useEffect` runs after every render where the dependency array values changed. When the hook updates `verification.progress.status` to "completed", React re-renders the component. The useEffect fires, sees the completed status, and calls `setStep(STEPS.RESULTS)`. This triggers another re-render that shows the results page. The `step` guard (`&& step === STEPS.PROCESSING`) prevents the effect from firing if the status becomes completed at some unexpected time.

**`STATUS_META`** is a constant object that maps each status string to its visual properties: label, text colour, background colour, border colour, dot colour. Having this lookup table means the UI for each status only needs to be defined once — every component (summary cards, table badges, progress legend) reads from the same source.

**`ProcessingPanel`** is a sub-component defined inside the same file. It renders the circular SVG progress ring and the elapsed timer. The timer uses its own `useEffect` with a `setInterval` that increments a seconds counter every 1000ms. The interval is cleaned up when `isRunning` becomes false to prevent memory leaks.

The SVG ring works as follows: a full circle has circumference `2πr`. Setting `stroke-dasharray` to the full circumference and `stroke-dashoffset` to some fraction of that circumference creates a "partially drawn" circle. When `percent` is 0, the offset equals the full circumference (line is completely hidden). When `percent` is 100, the offset is 0 (line is fully drawn). The CSS `transition` property animates changes smoothly.

**`ResultsPage`** is another sub-component. It manages its own `page` state for pagination, independent of the parent. When `filter` or `search` change (passed as props), a `useEffect` resets `page` to 1 — without this, changing the filter could leave you on page 10 of a filtered list that only has 1 page.

### 6.5 API Client (`src/services/api.js`)

**axios instance configuration:**

```js
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});
```

Setting `Content-Type: application/json` as a default header means all requests (except multipart uploads) will have this header automatically. The upload endpoint overrides it with `'Content-Type': 'multipart/form-data'`.

**The response interceptor** runs for every failed response (any HTTP status ≥ 400). It maps status codes to human-readable messages. The 422 case is handled specially: it passes the server's `detail` field through, because 422 responses from FastAPI contain field-level validation messages that are more useful than a generic string. For other codes, a human-readable message is substituted so the user never sees raw technical error text.

**`uploadFile(file, emailColumn)`** creates a `FormData` object. `FormData` is the browser's built-in way to send multipart/form-data requests. `formData.append('file', file)` attaches the File object (not its bytes — the browser handles serialisation). The resulting request looks identical to what a standard HTML form would submit.

**`startVerification(inputId, config)`** translates camelCase frontend config keys to the snake_case that the backend expects (`checkDns` → `check_dns`, `emailColumn` → `email_column`). This translation layer means the frontend can use JavaScript conventions and the backend can use Python conventions without either side needing to know about the other's naming style.

### 6.6 Verification Hook (`src/hooks/useVerification.js`)

This hook extracts all job management logic out of `MainWorkflow.jsx`. Without it, the component would need interval references, failure counters, and polling callbacks all mixed in with its UI state.

**Refs vs state:** The hook uses `useRef` for `jobIdRef` and `intervalRef` rather than `useState`. The difference is that `useState` causes a re-render when the value changes; `useRef` does not. The interval ID and job ID do not need to cause re-renders — they are internal bookkeeping. Using `useState` for them would cause unnecessary renders every time the interval started or the job ID was set.

**`_startPolling(jobId)`** creates an interval that fires every 1000ms. Inside the interval callback, `consecutiveFailures` is a closure variable — each call to `_startPolling` creates a new counter, shared across all ticks of that interval. If a tick succeeds, `consecutiveFailures` resets to 0. If three consecutive ticks fail (network error, server unreachable), polling stops and an error is set. This tolerates brief network hiccups without immediately failing.

The callback is `async` despite running inside `setInterval`. This is valid — the interval does not wait for the previous async call to finish before firing again. If a poll request takes longer than 1 second (which should not happen with a local server), two requests could be in flight simultaneously. This is acceptable for a progress poll.

**`_stopPolling()`** calls `clearInterval` with the stored ID. It also sets `intervalRef.current = null`, which is important because `clearInterval` does not reset the reference — without the null assignment, stale code could call `clearInterval(null)`, which is harmless but would indicate a bug.

**`cancel()`** is marked `async` because it calls `cancelJob(jobId)` which makes a network request. The `try/catch` with an empty catch block is deliberate — cancellation is best-effort. If the server is unreachable, there is nothing useful to do. The UI still shows "cancelled" because the hook set the status locally.

### 6.7 UI Primitive Components

**`ErrorBoundary.jsx`** is a class component because error boundaries cannot be written as function components — React's `getDerivedStateFromError` and `componentDidCatch` lifecycle methods are only available on class components. `getDerivedStateFromError` is a static method that receives the error and returns new state; it cannot have side effects. `componentDidCatch` runs after the render and can have side effects (like logging). The two methods have different purposes by design.

The `handleReset` arrow function in the class calls `window.location.reload()` rather than just `setState`. This is because an error in a component often leaves that component in an inconsistent state. Resetting the error boundary state would re-render the broken component, which might crash again immediately. A full page reload is the safest recovery.

**`Badge.jsx`** (used in older components) maps a status string to a colour scheme. It accepts a `status` prop and looks it up in a colour map. If the status is unknown, it falls back to a default grey style rather than throwing an error.

### 6.8 Upload Components

**`FileUpload.jsx`** handles drag-and-drop through four events: `onDragEnter`, `onDragOver`, `onDragLeave`, `onDrop`. Both `onDragEnter` and `onDragOver` must call `e.preventDefault()` — if `onDragOver` does not prevent the default, the browser will refuse the drop. `onDragLeave` resets the visual state. `onDrop` reads `e.dataTransfer.files[0]` to get the dropped file. After the redesign, most of this logic moved into `MainWorkflow.jsx` directly for the new drop zone design.

**`PasteInput.jsx`** uses a local `countEmails` function that splits on separators and counts tokens containing `@`. This count updates on every keystroke (via `onChange`) to give instant feedback. It is intentionally permissive — it counts anything with `@`, not just valid emails. The paste parser's deduplication and the verification engine's syntax check handle the rest.

### 6.9 Preview Components

After the redesign, preview rendering moved into `MainWorkflow.jsx` directly as the PREVIEW step. The key logic is the column highlight: when rendering the table header, the column that matches `selectedColumn` gets a blue background and an "email" badge. This visual cue tells the user at a glance which column was auto-detected.

The native `<select>` dropdown replaced the custom `ColumnSelector` component in the redesigned UI. A native select works better on mobile and requires no custom accessibility code.

### 6.10 Verification Components

**`ConfigPanel.jsx`** renders three toggle switches. Each toggle is a `<button role="switch">` — not a `<div>` or `<span>`. Using `role="switch"` makes the toggle accessible to screen readers and keyboard users. `aria-checked={checked}` communicates the current state. Clicking the button calls `setConfig(c => ({...c, [key]: !c[key]}))` — the spread operator creates a new object with all existing values, overriding only the one that changed. Mutation of the existing object is avoided because React uses reference equality to detect state changes.

**`ProgressTracker.jsx`** was replaced by `ProcessingPanel` in the redesign. The circular SVG ring with live percentage gives much clearer visual feedback than a horizontal progress bar.

### 6.11 Results Components

**`ResultsTable.jsx`** was replaced by the results table inside `ResultsPage`. The key improvement is the pagination algorithm, which shows page numbers intelligently: if there are 1,000 pages and you are on page 500, it shows `... 498 499 500 501 502 ... 1000` rather than 1,000 individual buttons.

The filter buttons on the summary cards work by calling `onFilterChange(filter === key ? 'all' : key)` — clicking a card that is already selected toggles it off. This toggle behaviour means users can click to narrow down to one status and click again to clear the filter.

### 6.12 Download Component

After the redesign, the download buttons are rendered at the bottom of `ResultsPage`. The three buttons call `onDownload('clean', 'csv')`, `onDownload('clean', 'xlsx')`, and `onDownload('excluded', 'csv')`. These translate to `window.open(url, '_blank')` calls in `handleDownload`. Opening in a new tab rather than the current tab means the user stays on the results page while the download happens — they can download multiple files without losing their place.

---

## 7. The Email Verification Logic

Think of verifying an email address like checking whether a postal address is real. You would:

1. **Check the format** — does it look like an address? A house number, a street name, a city, a postcode. If it says "not an address", you stop.
2. **Check for duplicates** — is this the same address you already verified earlier in this batch?
3. **Check if it's a fake address service** — is this one of those "receive mail for 10 minutes then discard" services, like a fake P.O. box that is really just a recycling bin?
4. **Check the city and country exist** — does the DNS system (the internet's directory service) know about this domain?
5. **Check if the building can receive mail** — does the domain have MX records, meaning it has mail servers set up to accept email?
6. **If all checks pass, it's valid.**

Here are the six checks in order:

**Check 1 — Syntax (format)**  
Every email address must follow the RFC 5321 standard. The local part (before `@`) has rules about which characters are allowed. The domain must have valid labels. The whole thing has length limits. `invalid-email`, `@nodomain`, `user@`, and `two@@signs` all fail here. If syntax fails, we return INVALID immediately — there is no point doing a DNS lookup on something that is not even a valid address format.

**Check 2 — Duplicate detection**  
Duplicate checking happens before domain checks because it is instant (hash lookup) and cheap. If `alice@test.com` appears on row 1 and row 47, row 47 gets DUPLICATE status. We check case-insensitively: `Alice@Test.COM` and `alice@test.com` are the same email address.

**Check 3 — Disposable domain**  
Services like mailinator.com, guerrillamail.com, and yopmail.com provide "throw-away" email addresses that anyone can use without registering. They are real email addresses from a technical standpoint — they would pass syntax, DNS, and MX checks. But they indicate a user who does not want to give their real address. The check is a simple list lookup.

**Check 4 — DNS existence**  
The domain part of the email (everything after `@`) must exist in the global DNS system. The check queries for A records (the domain's IP address). If the domain returns NXDOMAIN (the DNS system definitively says it does not exist), the email is INVALID. If the query times out (the DNS server did not respond in 5 seconds), the email is UNKNOWN — we cannot prove it is bad, only that we could not verify it.

**Check 5 — MX records (can it receive email?)**  
A domain can have an A record (a website) without having an MX record (mail servers). `google.com` has both. A domain registered yesterday for a website might not have email set up yet. The MX check asks: does this domain have mail servers configured? If not, any email sent to it would bounce. No MX records → INVALID.

**Check 6 — Classification**  
If all checks passed, the email is VALID, and we record which MX hosts were found as evidence.

---

## 8. The Classification Decision Tree

The classifier applies rules in strict priority order. The first rule that matches wins; no further rules are evaluated.

```
Input: syntax_valid, is_duplicate, is_disposable, dns_valid, mx_valid, check_dns, exclude_disposable

Rule 1: syntax_valid == False
        → INVALID  (reason: the format error message from email-validator)
        WHY FIRST: a DNS lookup on a malformed address wastes time and returns meaningless results.

Rule 2: is_duplicate == True
        → DUPLICATE  (reason: "Duplicate of earlier record in this batch")
        WHY BEFORE DOMAIN CHECKS: the domain may be valid, but the email was already seen.
        We do not want to issue a DNS request twice for the same domain.

Rule 3: is_disposable == True  AND  exclude_disposable == True
        → DISPOSABLE  (reason: "Known disposable domain: mailinator.com")
        WHY BEFORE DNS: the domain is real and would pass DNS checks.
        We classify it before DNS to avoid a wasted network lookup.

Rule 4 (only applies if check_dns == True):
        dns_valid == False  AND  mx_valid == False  AND  "NXDOMAIN" in reason
        → INVALID  (reason: "Domain does not exist")
        WHY: NXDOMAIN is a definitive response from the DNS system. The domain does not exist.
        
        dns_valid == False  AND  mx_valid == False  AND  "timeout" in reason
        → UNKNOWN  (reason: "Cannot verify domain: DNS lookup timeout (5s)")
        WHY: A timeout does not prove the domain is fake. It could be a network issue.

Rule 5: mx_valid == False  AND  NXDOMAIN reason
        → INVALID  (reason: "Domain does not exist")
        
        mx_valid == False  AND  other reason
        → INVALID  (reason: "No MX records: cannot receive email")
        WHY: No MX records means email cannot be delivered to this domain, period.

Rule 6: mx_valid is None  (meaning MX was not checked or was inconclusive)
        → UNKNOWN
        WHY: We cannot classify what we did not check.

Rule 7: dns_valid == False  AND  mx_valid == True
        → RISKY  (reason: "MX records found but no A/AAAA records — may be catch-all")
        WHY: This unusual combination can indicate a catch-all domain — one that accepts
        email for any address without individual mailboxes. Sending to catch-alls inflates
        your apparent delivery rate while your messages go unread.

Rule 8: Everything else
        → VALID  (reason: "Valid: syntax ok, MX records found (N hosts)")
        WHY: All checks passed. The domain exists, can receive email, is not disposable,
        is not a duplicate, and the format is correct.
```

---

## 9. How Concurrency Works

DNS lookups block the thread they run on. When Python calls `resolver.resolve('gmail.com', 'MX')`, that thread freezes and waits for the DNS server to respond. If you are verifying 10,000 emails one at a time, and each DNS lookup takes 50ms on average, the total time would be 500 seconds — over 8 minutes.

The solution is a thread pool: run many DNS lookups in parallel, each on its own thread. `ThreadPoolExecutor(max_workers=20)` creates a pool of 20 worker threads. When a job is submitted, one thread picks it up and runs `_verify_batch()`. Because the batch processes emails sequentially (not all at once), the 20 threads each handle one job at a time, allowing 20 jobs to run simultaneously.

```
Main thread (asyncio event loop)
├── serves all HTTP requests (non-blocking async def endpoints)
├── returns /progress poll responses — reads from job_store with _store_lock
└── submits jobs via executor.submit() — returns immediately, does not block

Worker thread 1  ──→  _verify_batch(job_1)  ──→  DNS lookups, classify, write progress
Worker thread 2  ──→  _verify_batch(job_2)  ──→  DNS lookups, classify, write progress
...up to MAX_WORKERS (default 20) threads
```

**Within a single batch, emails are verified sequentially.** This is a deliberate choice: processing them in parallel within a job would require sharing the `seen_emails` deduplication set across threads. The set would need a lock, the lock would add overhead, and duplicate detection would become more complex. Sequential processing per job is simpler and correct. The parallelism is across jobs (up to 20 at once), not within a single job.

**Thread safety in the job store:** When the worker thread calls `update_job_progress()`, it acquires `_store_lock`. When the API endpoint (running on the main event loop thread) calls `get_job()`, it also acquires `_store_lock`. These two operations cannot run at the same time — one will wait while the other holds the lock. This prevents the API from reading a half-updated counts dictionary. All reads and writes in both `job_store.py` and `input_store.py` go through the same lock pattern.

**Counts are passed as copies, not references.** The worker calls `update_job_progress(job_id, idx, dict(counts))` — `dict(counts)` creates a shallow copy of the counts dictionary before passing it. If you passed the original dict reference, the job store and the worker thread would share the same object: a read in the API and a write in the worker could race. The copy eliminates this race.

**Cancellation is cooperative, not forceful.** Python does not provide a way to kill a running thread from outside. Instead, the worker checks `get_job(job_id).status == "cancelled"` before processing each email. When the user cancels, the API sets the status to "cancelled" in the job store. The worker sees this on its next iteration and returns cleanly.

**Why not async/await for DNS?** Python's asyncio event loop runs on a single thread. For it to handle multiple DNS lookups at once, those lookups would need to be async-compatible. `dnspython` does have an async interface, but it is experimental and adds complexity. The thread pool approach is simpler: Python's thread pool handles the scheduling, and the GIL (Global Interpreter Lock) is released during I/O waits (DNS queries are I/O), so actual parallelism is achieved even with the GIL. Two threads both waiting on DNS responses are genuinely running in parallel — the GIL is not held during the wait.

**Rate limiting:** The `REQUEST_DELAY` sleep (default 0.1 s) runs between each DNS check within a job. This limits one job to roughly 10 DNS requests per second. With 20 concurrent jobs the peak is 200 DNS requests/second. For typical internal use this is fine. DNS resolvers will begin throttling at a few hundred requests/second from a single IP. To adjust throughput, change `MAX_WORKERS` and `REQUEST_DELAY` in `backend/.env`.

---

## 10. How Memory and Data Lifecycle Works

The application has no database. All state lives in Python dictionaries in memory.

**Input store lifecycle:**
1. File uploaded → entry created in `_store` with `expires_at = now + 60 minutes`
2. Preview requested → entry read from `_store`
3. Verification started → `start_verification_job` reads from `_store`
4. 60 minutes elapse → `_cleanup_expired()` removes the entry and deletes the temp file
5. OR: user clicks "Start Over" → `handleReset()` calls `delete_input(inputId)` immediately

**Job store lifecycle:**
1. `POST /verify/start` → job created in `_store` with status "idle"
2. Worker starts → status set to "running"
3. Each poll → job read from `_store`
4. Worker finishes → status set to "completed", results written to `_store`
5. 60 minutes elapse → `_cleanup_expired()` removes the job and its results
6. After download → results remain in memory (there is no explicit deletion after download)

**Temp files:** When a file is uploaded, its bytes are written to a temp file (e.g., `C:\Users\...\AppData\Local\Temp\tmpufmsecgc.csv`). The temp file is needed as a backup copy. Currently the application reads from the in-memory parsed data, not the temp file, but the temp file would allow re-parsing if needed. Temp files are deleted when the input expires or is explicitly deleted.

**What happens on server restart:** Everything in `_store` is gone. The dicts are process-local. No data persists. This is intentional — the application processes one file at a time for internal use. If persistence were needed, a database like SQLite or Redis would be added.

**Memory estimation:** A 50,000-row job with one column per row stores approximately 4 MB of row data in memory (each email string is ~25 bytes, plus dict overhead, plus 50,000 result objects). The in-memory results for a completed job add another ~6 MB. Total peak usage for one active job: roughly 15–20 MB, well within available server memory.

---

## 10a. The Counts Reconciliation Invariant

Every job enforces a hard invariant at completion:

```
sum(counts.values()) == input_total
```

Where `input_total` is the number of rows in the original uploaded file or paste — not the number of non-blank email cells, not the number of syntactically valid emails. Every single row produces exactly one classification and is counted exactly once.

**How the invariant is maintained:**

1. **The CSV parser preserves blank rows.** Previously, `parse_csv` dropped rows where every cell was empty. If a file had 1,000 rows but 50 had blank email cells, `total_rows` was 950 and the counts only summed to 950 — 50 records silently lost. The fix: blank rows are now kept as all-empty-string dicts `{"email": ""}`.

2. **The worker classifies blank cells as INVALID.** When `_verify_batch` encounters a row whose email value is empty after stripping, it immediately produces `{"status": "invalid", "reason": "Empty email value in this row"}` without calling the verification engine.

3. **`input_total` is the authoritative denominator.** The `Job` dataclass stores `input_total` (the field was renamed from `total` to make the semantics explicit). `complete_job()` logs a warning if `sum(counts) != input_total` before writing, so any future regression is immediately visible in the server logs.

4. **Both `/progress` and `/results` use `job.input_total`.** The frontend reads `verification.progress.total` as the denominator for all percentage calculations — it comes from the backend, not from the `totalRows` state variable set at upload time.

5. **The disposable domain list was corrected.** `example.com`, `example.org`, `example.net`, and `test.com` were incorrectly listed as disposable email providers. They are RFC 2606 reserved documentation/testing domains. Addresses like `alice@test.com` were silently classified as DISPOSABLE instead of going through normal DNS/MX checks, making every category count wrong. These four domains were removed from `disposable_domains.txt`.

**Why this matters:** Without this invariant, the results summary shows numbers that don't add up to the total. A user uploading 10,000 addresses and seeing "5,800 valid + 1,200 invalid + 800 duplicate + 600 disposable + 400 unknown = 8,800" would have 1,200 records unaccounted for. With the invariant, every number on the screen is consistent and auditable.

---

## 11. Security Decisions

Every security measure was chosen to prevent a specific attack:

**File extension + MIME validation**  
Prevents disguised file uploads. A malicious user could rename `malware.exe` to `emails.csv`. Extension validation alone is not enough — the MIME type check reads the first 2048 bytes of the file and compares its binary signature. An `.exe` file starts with the bytes `4D 5A` ("MZ"), not the bytes of a CSV. Even if `python-magic` is unavailable, the extension check still runs as a first line of defence.

**10 MB file size limit**  
Prevents memory exhaustion. A 500 MB file uploaded to an application that reads it all into memory at once would use 500 MB of RAM. At the parsing stage, pandas may create several in-memory copies, so a 500 MB file could use 2 GB of RAM. The 10 MB limit keeps memory usage predictable.

**11 MB request body ceiling (middleware)**  
The file size limit in `file_parser.py` runs after the bytes are read into memory. If a 500 MB file were uploaded, the server would read 500 MB before rejecting it. The middleware limit blocks the request at the HTTP layer before reading any body, by checking the `Content-Length` header. These are two different defence layers at different points in the pipeline.

**Security response headers**  
- `X-Content-Type-Options: nosniff` — a CSV file containing `<script>alert('xss')</script>` would be executed as JavaScript if the browser "sniffed" the content type. This header forces the browser to use the declared MIME type.
- `X-Frame-Options: DENY` — prevents the application from being loaded in an `<iframe>` by another site, which is the vector for clickjacking attacks.
- `Cache-Control: no-store` on API routes — prevents browsers and proxies from caching API responses, which could cause sensitive data to be stored in browser caches.

**No CAPTCHA bypass, no proxy rotation**  
The verification engine uses honest DNS queries to public DNS servers. It does not fake User-Agent strings, rotate IP addresses, or solve CAPTCHAs to access data that is intentionally hidden. These are ethical constraints — the application does only what is publicly and legitimately accessible.

**Safe temp file naming**  
`tempfile.NamedTemporaryFile()` lets the operating system choose the filename using a secure random process. If the application named temp files `upload_{input_id}.csv`, an attacker who guessed another user's `input_id` could construct the temp file path and try to access it directly. Random OS-chosen filenames prevent this.

**Secrets in `.env`, never in source code**  
Configuration values like API keys or passwords are loaded from `.env` by `python-dotenv`. The `.env` file is listed in `.gitignore` and is never committed to source control. The `.env.example` file documents the variables without containing real values.

**React ErrorBoundary**  
If a component crashes while rendering (e.g., tries to call `.map()` on `undefined`), without an error boundary the entire React tree would unmount, leaving a blank white page with no explanation. The ErrorBoundary catches the error, shows a recovery screen, and logs the technical details without crashing the user's session entirely.

---

## 12. How the Frontend and Backend Stay in Sync

The frontend never shares memory with the backend. They communicate exclusively through HTTP requests. This creates a question: how does the frontend know when verification is finished?

**Polling vs WebSockets:** WebSockets would be the "correct" solution — the backend pushes progress updates to the frontend as they happen. But WebSockets add significant complexity (connection management, reconnect logic, authentication). For a job that takes 10–60 seconds, polling every 1 second adds at most 60 HTTP requests. Each request is tiny (a few hundred bytes of JSON). The overhead is negligible. Polling was chosen over WebSockets for simplicity.

**The polling loop in `useVerification.js`:**

```
setInterval runs every 1000ms
  → GET /api/v1/verify/{jobId}/progress
    → returns { status, total, processed, counts }
  → update React state
  → React re-renders progress bar + counts
  → if status === 'completed':
      → clearInterval (stop polling)
      → GET /api/v1/verify/{jobId}/results
        → store results in state
```

The backend job store is updated every 10 emails by the worker thread. So at a polling interval of 1 second, and with 10 emails processed per update, the UI shows progress in steps of roughly 10 emails at a time. This is smooth enough to feel responsive.

**The `input_id` / `job_id` handoff:**

The frontend stores two separate IDs: `inputId` (from the upload) and `jobId` (from starting verification). The input is used to look up the parsed data. The job is used to track verification progress. They are linked in the backend (the job store stores the `input_id` alongside the job), but the frontend only needs to know the `job_id` after verification starts — `inputId` is only needed to start verification.

This separation means you could theoretically run multiple verification jobs on the same uploaded input (with different settings). The architecture supports this even though the UI does not expose it.

---

## 13. Testing Strategy

**Unit tests** test individual functions in isolation, with no network calls, no file system access, and no running HTTP server. They are fast (the entire unit test suite runs in under 0.3 seconds). Examples:
- `test_syntax.py` — calls `check_syntax()` with valid and invalid email strings, checks the returned tuple.
- `test_classifier.py` — calls `classify()` with every combination of inputs, checks the returned status. DNS results are passed as function arguments (not looked up), so no network is needed.
- `test_paste_parser.py` — calls `parse_pasted_emails()` with various separator combinations and duplication scenarios.

**Integration tests** test full HTTP round-trips using FastAPI's `TestClient`. `TestClient` runs the full application stack (middleware, routing, endpoint code, service layer) in-process, without starting a real server. Network calls that would normally go to DNS servers are either bypassed (by passing `check_dns=False` in the test config) or mocked. Examples:
- `test_input_api.py` — uploads a CSV, verifies the response, fetches the preview, checks the structure.
- `test_verification_api.py` — uploads, starts a job without DNS checks, waits for completion, checks results.
- `test_download_api.py` — completes a job, requests all six download formats, checks content type and byte structure.
- `test_hardening.py` — checks that every API response has the security headers, that a request over 11 MB gets a 413, and that error responses have the expected JSON shape.

**Frontend tests** use Vitest (a Vite-compatible alternative to Jest) and React Testing Library. They render components into a virtual DOM and interact with them the same way a user would (by looking for elements by role and text). They do not make real HTTP requests — the tests cover component rendering and state without backend dependency.

The final counts: **147 backend tests** (all passing), **23 frontend tests** (all passing), **170 total**.

---

## 14. Known Limitations and Trade-offs

**DNS checks prove domain deliverability, not mailbox existence**  
MX records confirm that a domain has mail servers. They do not confirm that `alice@domain.com` is a real mailbox. Many domains have catch-all configurations where every email address (including `zzz999@domain.com`) appears to be valid because the server accepts everything and routes it somewhere. SMTP probing (connecting to the mail server and asking "does this mailbox exist?") would be more accurate, but most mail servers block it, and legitimate mail servers increasingly return false positives to prevent spam list harvesting. SMTP probing is disabled by default.

**The disposable domain list has 20 entries — and must not include RFC 2606 reserved domains**
There are thousands of known disposable email providers. The list in `app/data/disposable_domains.txt` covers only the most common ones. Crucially, `example.com`, `example.org`, `example.net`, and `test.com` must never appear in this list — they are IANA/RFC 2606 reserved domains for documentation and testing, not throwaway email services. Including them causes every test address like `alice@test.com` to be classified as DISPOSABLE rather than going through normal DNS/MX checks, breaking all category counts. To improve real-world coverage, replace the file contents with a community-maintained list such as the one at `https://github.com/disposable-email-domains/disposable-email-domains`. The loading code requires no changes — it reads whatever is in the file.

**No persistence across server restarts**  
Restarting the backend process clears all uploaded data, in-progress jobs, and results. This is a fundamental consequence of using in-memory storage. If the server restarts while a 10-minute verification job is running, the job is lost. For the intended use case (processing one file at a time in an internal tool), this is acceptable. Adding SQLite or Redis would solve this if persistence were required.

**Single-process only**  
The in-memory stores are Python dictionaries local to one process. If the application were run across multiple processes (for load balancing), each process would have its own independent store. An upload on process A and a verification on process B would result in a 404 because process B's store does not contain the input that process A stored. Solving this requires a shared external store (Redis, database), which is out of scope for this tool.

**Rate limiting is per-job, not global**  
The `REQUEST_DELAY` sleep is applied within each verification job. If 20 jobs run simultaneously (the full thread pool), each with 0.1s delay, the application could send 200 DNS requests per second. For typical usage (one job at a time, internal network), this is not a problem. For high-throughput production use, a global rate limiter would be needed.

**The `--reload` flag clears memory**  
Uvicorn's `--reload` flag restarts the worker process whenever a Python file changes. Because all data is in-memory, this clears all uploaded inputs and running jobs. Use `uvicorn app.main:app --port 8000` (without `--reload`) when actively processing data. Use `START_BACKEND.ps1` which runs without `--reload` by default.

---

*End of Reverse Engineering Document*  
*MailClean Pro — Mavrix Technologies*  
*Document covers all backend and frontend code as of the final committed state.*
