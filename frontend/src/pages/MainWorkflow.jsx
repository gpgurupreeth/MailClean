/**
 * MainWorkflow — Single-page email verification workflow.
 * Phase 2 version: Uses clearly labelled mock data to demonstrate the complete flow.
 * No real API calls yet — backend integration happens in Phase 9.
 */

import React, { useState } from 'react';
import FileUpload from '../components/upload/FileUpload.jsx';
import PasteInput from '../components/upload/PasteInput.jsx';
import DataPreview from '../components/preview/DataPreview.jsx';
import ColumnSelector from '../components/preview/ColumnSelector.jsx';
import ConfigPanel from '../components/verification/ConfigPanel.jsx';
import ProgressTracker from '../components/verification/ProgressTracker.jsx';
import ResultsSummary from '../components/results/ResultsSummary.jsx';
import FilterPanel from '../components/results/FilterPanel.jsx';
import ResultsTable from '../components/results/ResultsTable.jsx';
import DownloadPanel from '../components/download/DownloadPanel.jsx';
import Button from '../components/ui/Button.jsx';
import Alert from '../components/ui/Alert.jsx';

// MOCK DATA — Clearly labelled for Phase 2
const MOCK_PREVIEW_DATA = [
  { name: 'Alice',   email: 'alice@company.com',    phone: '555-0001' },
  { name: 'Bob',     email: 'bob@example.org',      phone: '555-0002' },
  { name: 'Charlie', email: 'charlie@test.com',     phone: '555-0003' },
  { name: 'Diana',   email: 'invalid-email',        phone: '555-0004' },
  { name: 'Eve',     email: 'eve@mailinator.com',   phone: '555-0005' },
  { name: 'Frank',   email: 'alice@company.com',    phone: '555-0006' }, // Duplicate
  { name: 'Grace',   email: 'grace@domain.com',     phone: '555-0007' },
];

const MOCK_RESULTS = [
  { email: 'alice@company.com',    status: 'valid',      reason: 'Syntax valid, DNS ok, MX record found' },
  { email: 'bob@example.org',      status: 'valid',      reason: 'Syntax valid, DNS ok, MX record found' },
  { email: 'charlie@test.com',     status: 'unknown',    reason: 'DNS lookup timeout' },
  { email: 'invalid-email',        status: 'invalid',    reason: 'Invalid email format' },
  { email: 'eve@mailinator.com',   status: 'disposable', reason: 'Known disposable domain' },
  { email: 'alice@company.com',    status: 'duplicate',  reason: 'Duplicate of earlier record' },
  { email: 'grace@domain.com',     status: 'risky',      reason: 'Catch-all domain detected' },
];

const MOCK_COUNTS = {
  valid:      2,
  invalid:    1,
  duplicate:  1,
  disposable: 1,
  unknown:    1,
  risky:      1,
};

// Workflow steps
const STEPS = {
  INPUT:        'input',
  PREVIEW:      'preview',
  CONFIG:       'config',
  PROCESSING:   'processing',
  RESULTS:      'results',
};

export default function MainWorkflow() {
  // Current workflow step
  const [step, setStep] = useState(STEPS.INPUT);

  // Input state
  const [inputMode, setInputMode] = useState('file'); // 'file' | 'paste'
  const [selectedFile, setSelectedFile] = useState(null);
  const [pastedText, setPastedText] = useState('');

  // Preview state
  const [previewData, setPreviewData] = useState([]);
  const [columns, setColumns] = useState([]);
  const [selectedColumn, setSelectedColumn] = useState(null);

  // Verification config
  const [config, setConfig] = useState({
    excludeDisposable: true,
    checkDns: true,
    keepUnknown: true,
  });

  // Processing state
  const [progress, setProgress] = useState({
    status: 'idle',
    total: 0,
    processed: 0,
    counts: {},
  });

  // Results state
  const [results, setResults] = useState([]);
  const [filter, setFilter] = useState('all');
  const [search, setSearch] = useState('');

  // ==================== HANDLERS (Mock Logic) ====================

  const handleFileSelect = (file) => {
    setSelectedFile(file);
  };

  const handleInputNext = () => {
    // Mock: simulate file parsing
    if (inputMode === 'file' && selectedFile) {
      setPreviewData(MOCK_PREVIEW_DATA);
      setColumns(['name', 'email', 'phone']);
      setSelectedColumn('email'); // Auto-select
      setStep(STEPS.PREVIEW);
    } else if (inputMode === 'paste' && pastedText.trim()) {
      // Parse pasted text into emails
      const emails = pastedText
        .split(/[\n,;]+/)
        .map((s) => s.trim())
        .filter((s) => s.includes('@'));
      
      const mockData = emails.map((email) => ({ email }));
      setPreviewData(mockData);
      setColumns(['email']);
      setSelectedColumn('email');
      setStep(STEPS.PREVIEW);
    }
  };

  const handlePreviewNext = () => {
    if (!selectedColumn) return;
    setStep(STEPS.CONFIG);
  };

  const handleStartVerification = () => {
    setStep(STEPS.PROCESSING);

    // Simulate processing
    setProgress({
      status: 'running',
      total: MOCK_RESULTS.length,
      processed: 0,
      counts: {},
    });

    // Fake progress updates
    let processed = 0;
    const interval = setInterval(() => {
      processed++;
      
      setProgress((prev) => ({
        ...prev,
        processed,
        counts: {
          valid: Math.floor(Math.random() * 3),
          invalid: Math.floor(Math.random() * 2),
          duplicate: Math.floor(Math.random() * 2),
          disposable: Math.floor(Math.random() * 2),
          unknown: Math.floor(Math.random() * 2),
          risky: Math.floor(Math.random() * 2),
        },
      }));

      if (processed >= MOCK_RESULTS.length) {
        clearInterval(interval);
        setProgress({
          status: 'completed',
          total: MOCK_RESULTS.length,
          processed: MOCK_RESULTS.length,
          counts: MOCK_COUNTS,
        });
        setResults(MOCK_RESULTS);
        setTimeout(() => setStep(STEPS.RESULTS), 500);
      }
    }, 400);
  };

  const handleCancelVerification = () => {
    setProgress((prev) => ({ ...prev, status: 'cancelled' }));
    setStep(STEPS.CONFIG);
  };

  const handleDownload = (type, format) => {
    // Mock: in Phase 9 this will trigger real API download
    alert(`[MOCK] Downloading ${type} file as ${format.toUpperCase()}.\nThis will be implemented in Phase 9.`);
  };

  const handleReset = () => {
    setStep(STEPS.INPUT);
    setSelectedFile(null);
    setPastedText('');
    setPreviewData([]);
    setResults([]);
    setProgress({ status: 'idle', total: 0, processed: 0, counts: {} });
    setFilter('all');
    setSearch('');
  };

  // Filter results
  const filteredResults = results.filter((r) => {
    const matchesFilter = filter === 'all' || r.status === filter;
    const matchesSearch = !search || r.email.toLowerCase().includes(search.toLowerCase());
    return matchesFilter && matchesSearch;
  });

  // ==================== RENDER ====================

  return (
    <div className="space-y-6">
      {/* Mock Data Notice */}
      <Alert type="info" title="Phase 2 — UI Foundation">
        This interface uses <strong>mock data</strong> to demonstrate the complete workflow. 
        Backend integration will be implemented in Phase 9.
      </Alert>

      {/* STEP 1 — INPUT */}
      {step === STEPS.INPUT && (
        <div className="space-y-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Upload or Paste Emails</h2>
            <p className="text-sm text-gray-500 mt-1">
              Choose how you want to provide email addresses for verification.
            </p>
          </div>

          {/* Input Mode Tabs */}
          <div className="flex gap-2 border-b border-gray-200">
            <button
              onClick={() => setInputMode('file')}
              className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                inputMode === 'file'
                  ? 'border-primary-600 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              Upload File
            </button>
            <button
              onClick={() => setInputMode('paste')}
              className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                inputMode === 'paste'
                  ? 'border-primary-600 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              Paste Emails
            </button>
          </div>

          {/* Input Content */}
          <div className="card p-6">
            {inputMode === 'file' ? (
              <FileUpload onFileSelect={handleFileSelect} />
            ) : (
              <PasteInput value={pastedText} onChange={setPastedText} />
            )}

            <div className="flex justify-end mt-6">
              <Button
                variant="primary"
                onClick={handleInputNext}
                disabled={
                  (inputMode === 'file' && !selectedFile) ||
                  (inputMode === 'paste' && !pastedText.trim())
                }
              >
                Continue to Preview
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* STEP 2 — PREVIEW */}
      {step === STEPS.PREVIEW && (
        <div className="space-y-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Preview Data</h2>
            <p className="text-sm text-gray-500 mt-1">
              Review the extracted data and select the email column.
            </p>
          </div>

          <div className="card p-6 space-y-6">
            {columns.length > 1 && (
              <ColumnSelector
                columns={columns}
                selectedColumn={selectedColumn}
                onSelect={setSelectedColumn}
              />
            )}

            <DataPreview
              data={previewData}
              columns={columns}
              selectedColumn={selectedColumn}
            />

            <div className="flex justify-between pt-4 border-t border-gray-200">
              <Button variant="outline" onClick={() => setStep(STEPS.INPUT)}>
                Back
              </Button>
              <Button
                variant="primary"
                onClick={handlePreviewNext}
                disabled={!selectedColumn}
              >
                Continue to Configuration
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* STEP 3 — CONFIG */}
      {step === STEPS.CONFIG && (
        <div className="space-y-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Configure Verification</h2>
            <p className="text-sm text-gray-500 mt-1">
              Adjust verification settings or use the defaults.
            </p>
          </div>

          <div className="card p-6 space-y-6">
            <ConfigPanel config={config} onChange={setConfig} />

            <div className="flex justify-between pt-4 border-t border-gray-200">
              <Button variant="outline" onClick={() => setStep(STEPS.PREVIEW)}>
                Back
              </Button>
              <Button variant="primary" onClick={handleStartVerification}>
                Start Verification
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* STEP 4 — PROCESSING */}
      {step === STEPS.PROCESSING && (
        <div className="space-y-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Verifying Emails</h2>
            <p className="text-sm text-gray-500 mt-1">
              Please wait while we verify each email address.
            </p>
          </div>

          <ProgressTracker
            progress={progress}
            onCancel={handleCancelVerification}
          />
        </div>
      )}

      {/* STEP 5 — RESULTS */}
      {step === STEPS.RESULTS && (
        <div className="space-y-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Verification Results</h2>
            <p className="text-sm text-gray-500 mt-1">
              Review the results, filter classifications, and download the clean file.
            </p>
          </div>

          <ResultsSummary counts={MOCK_COUNTS} total={MOCK_RESULTS.length} />

          <div className="card p-6 space-y-4">
            <FilterPanel
              filter={filter}
              onFilterChange={setFilter}
              search={search}
              onSearchChange={setSearch}
            />
            <ResultsTable results={filteredResults} />
          </div>

          <DownloadPanel
            jobId="mock-job-123"
            counts={MOCK_COUNTS}
            onDownload={handleDownload}
            onReset={handleReset}
          />
        </div>
      )}
    </div>
  );
}
