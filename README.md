# MailClean Pro

**Bulk Email Verification & Cleaning Tool**  
Developed by **Mavrix Technologies**

---

## Overview

MailClean Pro is a lightweight web application that allows users to:

1. Upload CSV/XLSX files or paste email addresses
2. Verify email addresses using independent verification modules
3. Identify duplicates, invalid addresses, and disposable email domains
4. Clean the dataset according to clearly defined rules
5. Download cleaned CSV or Excel files

---

## Technology Stack

### Frontend
- React 18
- Vite 6
- Tailwind CSS
- Axios

### Backend
- Python 3.13+
- FastAPI
- Uvicorn
- email-validator
- dnspython
- Pandas
- OpenPyXL

### Testing
- Pytest (backend)
- Vitest + React Testing Library (frontend)

---

## Project Structure

```
mail-validator/
├── backend/              # Python FastAPI backend
│   ├── app/
│   │   ├── api/         # REST API routes
│   │   ├── services/    # Business logic and verification engine
│   │   ├── schemas/     # Pydantic models
│   │   ├── models/      # Data models
│   │   ├── workers/     # Concurrency management
│   │   ├── utils/       # Utilities
│   │   └── data/        # Static data (disposable domains, etc.)
│   ├── tests/           # Backend tests
│   └── requirements.txt
│
├── frontend/            # React frontend
│   ├── src/
│   │   ├── components/  # Reusable React components
│   │   ├── pages/       # Page components
│   │   ├── services/    # API client
│   │   ├── hooks/       # Custom React hooks
│   │   └── styles/      # Global styles
│   └── package.json
│
├── data/                # Temporary data storage
│   ├── uploads/         # Uploaded files (temporary)
│   └── processed/       # Processing results (temporary)
│
└── docs/                # Additional documentation
```

---

## Installation and Setup

### Prerequisites

- **Python 3.13+**
- **Node.js 18+**
- **npm 9+**
- **Git**

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   ```

3. Activate the virtual environment:
   - **Windows**: `venv\Scripts\activate`
   - **macOS/Linux**: `source venv/bin/activate`

4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

5. Create a `.env` file from the template:
   ```bash
   cp ../.env.example .env
   ```

6. Run the backend server:
   ```bash
   uvicorn app.main:app --reload
   ```

   The backend will be available at: **http://localhost:8000**

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Run the development server:
   ```bash
   npm run dev
   ```

   The frontend will be available at: **http://localhost:5173**

---

## Running Tests

### Backend Tests

```bash
cd backend
pytest
```

Run with coverage:
```bash
pytest --cov=app --cov-report=html
```

### Frontend Tests

```bash
cd frontend
npm test
```

Run with UI:
```bash
npm run test:ui
```

---

## API Documentation

Once the backend is running, you can access:

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc
- **Health Check**: http://localhost:8000/health

---

## Development Status

### ✅ Phase 1 — Project Foundation (COMPLETE)

- FastAPI backend with health endpoint
- React + Vite + Tailwind CSS frontend
- Testing frameworks configured
- Environment variable loading
- Logging configured
- Project documentation

### ✅ Phase 2 — Frontend UI Foundation (COMPLETE)

- 23 React components: Button, Badge, Alert, Spinner, Input, FileUpload, PasteInput, DataPreview, ColumnSelector, ConfigPanel, ProgressTracker, ResultsSummary, FilterPanel, ResultsTable, DownloadPanel
- MainWorkflow 5-step state machine (INPUT → PREVIEW → CONFIG → PROCESSING → RESULTS)
- Design system: navy header, 6 email status colors, responsive layouts
- 20/20 frontend tests passing

### ✅ Phase 3 — Input and File Processing (COMPLETE)

- `POST /api/v1/input/upload`: CSV/XLSX upload, MIME validation, 10 MB limit
- `POST /api/v1/input/paste`: parse pasted emails (newline/comma/semicolon), deduplicate
- `GET /api/v1/input/{id}/preview`: structured preview with column metadata
- `DELETE /api/v1/input/{id}`: explicit cleanup
- Email column auto-detection: 4-tier priority (name > correo > contact > value-based)
- In-memory input store with UUID keys and 60 min expiry
- Temporary file lifecycle management
- 53/53 backend tests passing (45 new tests added)

### ✅ Phase 5 — Email Verification Engine (COMPLETE)

- Verification modules: syntax (RFC 5321/5322), DNS A/AAAA, MX records, disposable domain detection
- Classification engine: priority-ordered decision tree (invalid → duplicate → disposable → no-MX → timeout → risky → valid)
- Job store: in-memory state machine with 60-min TTL
- Verification worker: bounded ThreadPoolExecutor (max 20 workers), rate limiting, cancellation support
- API endpoints: POST /start, GET /progress, GET /results, POST /cancel
- 102/102 backend tests passing (49 new tests added)

### ✅ Phase 6 — Frontend Live Verification (COMPLETE)

- useVerification custom hook: manages job lifecycle, 1s polling, auto-transitions to results
- MainWorkflow.jsx: replaced simulation with live API calls
  - Real progress bar with accurate counts
  - Real results table with per-email status + reason
  - Error handling for job failures
- 20/20 frontend tests passing
- Full end-to-end flow working: upload → preview → config → verify → results

### 🔜 Phase 7 — Download & Export (Next)

- Download API: POST /api/v1/download/prepare → GET /download/{token}/clean.csv
- Support CSV and XLSX output formats
- Split downloads: clean (valid + duplicates), excluded (invalid + disposable), all
- Frontend: wire DownloadPanel to real download endpoints

---

## Environment Variables

See `.env.example` for a complete list of configurable environment variables.

Key settings:

| Variable | Description | Default |
|----------|-------------|---------|
| `MAX_FILE_SIZE_MB` | Maximum upload file size | 10 MB |
| `MAX_RECORDS` | Maximum number of email records | 50,000 |
| `MAX_WORKERS` | ThreadPoolExecutor max workers | 20 |
| `DNS_TIMEOUT` | DNS lookup timeout (seconds) | 5 |
| `ENABLE_SMTP_CHECK` | Enable optional SMTP verification | False |

---

## Important Notes

### Security and Privacy

- Email lists are **temporary** and **not stored permanently**
- No user authentication or database in the initial version
- Temporary files are cleaned up after job expiration
- File size and record limits are enforced
- No email lists are logged in full

### Verification Limitations

- **DNS/MX checks do not prove mailbox existence**
- Catch-all domains make verification inconclusive
- Some providers block SMTP verification
- Disposable domain lists require periodic updates
- Classify uncertain results as Unknown or Risky, not Valid

### Concurrency

- Uses bounded ThreadPoolExecutor for safe concurrency
- Max workers configurable via `MAX_WORKERS`
- DNS timeouts prevent blocking on slow resolvers
- Job state is in-memory and not durable across restarts

---

## Contributing

This is a proprietary project developed by Mavrix Technologies.

For issues or feature requests, contact the development team.

---

## License

© 2026 Mavrix Technologies. All rights reserved.

---

## Support

For questions or support, contact:  
**Mavrix Technologies**

---

**Version**: 0.1.0  
**Last Updated**: December 3, 2026
