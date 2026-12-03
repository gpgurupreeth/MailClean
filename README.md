# MailClean Pro

**Bulk Email Verification & Cleaning Tool**
Developed by **Mavrix Technologies**

---

## Overview

MailClean Pro verifies and cleans lists of email addresses without storing any data permanently. Upload a CSV or XLSX file (or paste addresses directly), configure verification options, then download the clean list.

**Verification checks (in priority order):**
1. **Syntax** — RFC 5321/5322 format validation
2. **Duplicate** — case-insensitive deduplication within the batch
3. **Disposable** — known temporary email providers (mailinator, guerrillamail, etc.)
4. **DNS** — domain A/AAAA record existence
5. **MX** — mail exchange records (domain can receive email)

**Output classifications:** `valid`, `invalid`, `duplicate`, `disposable`, `unknown`, `risky`

**Privacy guarantee:** no database, no authentication, no persistent storage. All data is held in memory for 60 minutes then automatically deleted.

---

## Quick Start

### Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.11+ |
| Node.js | 18+ |
| npm | 9+ |

### 1 — Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1          # Windows
# source venv/bin/activate            # macOS/Linux
pip install -r requirements.txt
copy ..\\.env.example .env           # Windows
# cp ../.env.example .env            # macOS/Linux
uvicorn app.main:app --reload
```

Backend starts on **http://localhost:8000**
Interactive API docs at **http://localhost:8000/api/docs**

### 2 — Frontend

```powershell
cd frontend
npm install
npm run dev
```

Frontend starts on **http://localhost:5173**

---

## Usage

1. Open **http://localhost:5173**
2. **Upload** a CSV/XLSX file or **paste** email addresses
3. **Review** the data preview and confirm the email column
4. **Configure** verification options (DNS checks, disposable exclusion)
5. **Start** verification — watch the live progress bar
6. **Download** the clean list (CSV or XLSX) or the full report

---

## Configuration (`.env`)

| Variable | Default | Description |
|----------|---------|-------------|
| `MAX_FILE_SIZE_MB` | `10` | Upload size limit |
| `MAX_RECORDS` | `50000` | Row limit per job |
| `MAX_WORKERS` | `20` | Verification thread pool size |
| `DNS_TIMEOUT` | `5` | DNS lookup timeout (seconds) |
| `MX_TIMEOUT` | `5` | MX lookup timeout (seconds) |
| `REQUEST_DELAY` | `0.1` | Delay between DNS requests (seconds) |
| `ENABLE_SMTP_CHECK` | `False` | Enable SMTP probing (optional) |
| `JOB_EXPIRATION_MINUTES` | `60` | In-memory job TTL |
| `VITE_API_URL` | `http://localhost:8000` | Frontend API base URL |

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Liveness probe |
| `POST` | `/api/v1/input/upload` | Upload CSV/XLSX |
| `POST` | `/api/v1/input/paste` | Paste email list |
| `GET` | `/api/v1/input/{id}/preview` | Preview parsed rows |
| `DELETE` | `/api/v1/input/{id}` | Delete input |
| `POST` | `/api/v1/verify/start` | Start verification job |
| `GET` | `/api/v1/verify/{id}/progress` | Poll job progress |
| `GET` | `/api/v1/verify/{id}/results` | Get full results |
| `POST` | `/api/v1/verify/{id}/cancel` | Cancel running job |
| `GET` | `/api/v1/download/{id}/clean.csv` | Download clean emails (CSV) |
| `GET` | `/api/v1/download/{id}/clean.xlsx` | Download clean emails (XLSX) |
| `GET` | `/api/v1/download/{id}/excluded.csv` | Download excluded with reasons (CSV) |
| `GET` | `/api/v1/download/{id}/excluded.xlsx` | Download excluded with reasons (XLSX) |
| `GET` | `/api/v1/download/{id}/all.csv` | Download full report (CSV) |
| `GET` | `/api/v1/download/{id}/all.xlsx` | Download full report (XLSX) |

---

## Running Tests

### Backend

```powershell
cd backend
.\venv\Scripts\Activate.ps1
pytest -v
# 147 tests across unit and integration
```

With coverage:
```powershell
pytest --cov=app --cov-report=html
```

### Frontend

```powershell
cd frontend
npm test          # watch mode
npm test -- --run # single run (CI)
# 23 tests
```

---

## Project Structure

```
mail-validator/
├── backend/
│   ├── app/
│   │   ├── api/v1/            # Route handlers (input, verification, download)
│   │   ├── middleware/        # Security headers, request size limit
│   │   ├── services/
│   │   │   ├── verifier/      # syntax, dns_check, disposable, classifier, engine
│   │   │   ├── file_parser.py
│   │   │   ├── paste_parser.py
│   │   │   ├── input_store.py
│   │   │   ├── job_store.py
│   │   │   └── download_generator.py
│   │   ├── workers/           # verification_worker, cleanup_worker
│   │   ├── schemas/           # Pydantic request/response models
│   │   ├── data/              # disposable_domains.txt
│   │   ├── config.py
│   │   └── main.py
│   └── tests/
│       ├── integration/       # API endpoint tests
│       └── unit/              # Service and parser unit tests
│
└── frontend/
    └── src/
        ├── components/
        │   ├── ui/            # Button, Badge, Alert, Spinner, ErrorBoundary
        │   ├── upload/        # FileUpload, PasteInput
        │   ├── preview/       # DataPreview, ColumnSelector
        │   ├── verification/  # ConfigPanel, ProgressTracker
        │   ├── results/       # ResultsSummary, FilterPanel, ResultsTable
        │   └── download/      # DownloadPanel
        ├── hooks/             # useVerification
        ├── pages/             # MainWorkflow
        ├── services/          # api.js (axios client)
        └── tests/
```

---

## Architecture Decisions

| Decision | Choice | Reason |
|----------|--------|--------|
| Storage | In-memory only | No database required; 60-min TTL suits one-time batch jobs |
| Concurrency | `ThreadPoolExecutor` (max 20) | Bounded — prevents DNS resolver flooding |
| Verification | Independent engine | No Reacher dependency; full control over classification logic |
| State (frontend) | Local React state + custom hook | No Redux needed for a single-workflow app |
| Download | Direct URL (`window.open`) | Browser handles `Content-Disposition` natively; no blob management needed |

---

## Security

- **No login/auth** — the application is designed for private/internal use
- **Input validation** — file extension + MIME type, 10 MB size limit, 50 000 row cap
- **Request size limit** — 11 MB hard ceiling before body is read
- **Security headers** on every response: `X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`, `Referrer-Policy`, `Cache-Control: no-store` on API routes
- **No CAPTCHA bypass, no proxy rotation, no fingerprint spoofing**
- **Honest User-Agent** for DNS probes
- **Temp files** named with `tempfile.NamedTemporaryFile` (no path traversal)
- **Secrets** in `.env`, never in code

---

## Limitations

- **DNS accuracy** — MX records prove a domain can receive mail; they don't prove an individual mailbox exists
- **SMTP probing** — disabled by default; many providers block or lie in SMTP responses
- **Disposable list** — 25 hand-curated domains; expand `app/data/disposable_domains.txt` with community lists as needed
- **No persistence** — restarting the server loses all in-progress jobs
- **Single-node only** — in-memory stores are not shared across multiple processes

---

## Development Status

| Phase | Status | Description |
|-------|--------|-------------|
| 1 | ✅ Complete | Project foundation, FastAPI + React scaffolding |
| 2 | ✅ Complete | Frontend UI (23 components, design system) |
| 3 | ✅ Complete | Input processing (CSV/XLSX parser, paste parser, preview API) |
| 4 | ✅ Complete | Frontend ↔ backend integration (axios client, live upload/preview) |
| 5 | ✅ Complete | Email verification engine (syntax, DNS, MX, disposable, classifier) |
| 6 | ✅ Complete | Live verification frontend (useVerification hook, real progress polling) |
| 7 | ✅ Complete | Download & export (CSV/XLSX for clean, excluded, all) |
| 8 | ✅ Complete | Error boundaries, security hardening, background cleanup |

**Current test counts:** 147 backend · 23 frontend · 170 total — all passing.
