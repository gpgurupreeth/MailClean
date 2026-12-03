/**
 * MainWorkflow — Single-page email verification workflow.
 * Phase 6: Connected to live backend verification API — real job polling, real results.
 *
 * Steps: INPUT → PREVIEW → CONFIG → PROCESSING → RESULTS
 */

import React, { useState, useCallback, useEffect } from 'react';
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
import { uploadFile, pasteEmails, getPreview } from '../services/api.js';
import { useVerification } from '../hooks/useVerification.js';

// Workflow steps
const STEPS = {
  INPUT:      'input',
  PREVIEW:    'preview',
  CONFIG:     'config',
  PROCESSING: 'processing',
  RESULTS:    'results',
};

export default function MainWorkflow() {
  // Current workflow step
  const [step, setStep] = useState(STEPS.INPUT);

  // Input state
  const [inputMode, setInputMode]       = useState('file'); // 'file' | 'paste'
  const [selectedFile, setSelectedFile] = useState(null);
  const [pastedText, setPastedText]     = useState('');

  // API-loading / error state
  const [loading, setLoading]   = useState(false);
  const [apiError, setApiError] = useState(null);

  // Preview state — populated from real API
  const [inputId, setInputId]               = useState(null);
  const [previewData, setPreviewData]       = useState([]);
  const [columns, setColumns]               = useState([]);
  const [selectedColumn, setSelectedColumn] = useState(null);
  const [totalRows, setTotalRows]           = useState(0);

  // Verification config
  const [config, setConfig] = useState({
    excludeDisposable: true,
    checkDns: true,
    keepUnknown: true,
  });

  // Verification hook — manages job lifecycle + polling
  const verification = useVerification();

  // Results state (filtered)
  const [filter, setFilter] = useState('all');
  const [search, setSearch] = useState('');

  // ==================== STEP 1: INPUT → PREVIEW ====================

  const handleFileSelect = useCallback((file) => {
    setSelectedFile(file);
    setApiError(null);
  }, []);

  const handleInputNext = async () => {
    setApiError(null);
    setLoading(true);

    try {
      let uploadResult;

      if (inputMode === 'file') {
        // Upload file to backend
        uploadResult = await uploadFile(selectedFile);

        // Fetch structured preview
        const preview = await getPreview(uploadResult.input_id);

        setInputId(uploadResult.input_id);
        setTotalRows(uploadResult.total_rows);
        setColumns(preview.metadata.detected_columns.map((c) => c.name));
        setSelectedColumn(uploadResult.suggested_email_column || null);

        // Build table rows from preview_rows
        setPreviewData(
          preview.preview_rows.map((row) => row.raw_data)
        );
      } else {
        // Paste path
        const pasteResult = await pasteEmails(pastedText);
        const preview = await getPreview(pasteResult.input_id);

        setInputId(pasteResult.input_id);
        setTotalRows(pasteResult.total_emails);
        setColumns(['email']);
        setSelectedColumn('email');
        setPreviewData(
          preview.preview_rows.map((row) => row.raw_data)
        );
      }

      setStep(STEPS.PREVIEW);
    } catch (err) {
      setApiError(err.message || 'Failed to process input. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  // ==================== STEP 2: PREVIEW → CONFIG ====================

  const handlePreviewNext = () => {
    if (!selectedColumn) return;
    setStep(STEPS.CONFIG);
  };

  // ==================== STEP 3: CONFIG → PROCESSING ====================

  const handleStartVerification = async () => {
    setStep(STEPS.PROCESSING);

    // Start verification job via hook.
    // If the backend restarted since upload (in-memory store was wiped),
    // verification.start() will catch the 404 and set verification.error,
    // which the PROCESSING step renders with a "go back" option.
    await verification.start(inputId, {
      emailColumn: selectedColumn,
      checkDns: config.checkDns,
      excludeDisposable: config.excludeDisposable,
      keepUnknown: config.keepUnknown,
    });
  };

  const handleCancelVerification = () => {
    verification.cancel();
    setStep(STEPS.CONFIG);
  };

  // When job completes → move to RESULTS
  useEffect(() => {
    if (verification.progress.status === 'completed' && step === STEPS.PROCESSING) {
      setStep(STEPS.RESULTS);
    }
  }, [verification.progress.status, step]);

  // ==================== STEP 5: DOWNLOAD / RESET ====================

  const handleDownload = (type, format) => {
    const jobId = verification.progress.jobId;
    if (!jobId) return;

    // Build download URL
    const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    const url = `${baseUrl}/api/v1/download/${jobId}/${type}.${format}`;

    // Trigger download by opening URL in new window
    // Browser will auto-download because of Content-Disposition header
    window.open(url, '_blank');
  };

  const handleReset = () => {
    setStep(STEPS.INPUT);
    setSelectedFile(null);
    setPastedText('');
    setInputId(null);
    setPreviewData([]);
    setColumns([]);
    setSelectedColumn(null);
    setTotalRows(0);
    setFilter('all');
    setSearch('');
    setApiError(null);
    verification.reset();
  };

  // ==================== DERIVED STATE ====================

  const filteredResults = verification.results.filter((r) => {
    const matchesFilter = filter === 'all' || r.status === filter;
    const matchesSearch = !search || r.email.toLowerCase().includes(search.toLowerCase());
    return matchesFilter && matchesSearch;
  });

  const canProceedFromInput =
    (inputMode === 'file' && selectedFile !== null) ||
    (inputMode === 'paste' && pastedText.trim().length > 0);

  // ==================== RENDER ====================

  return (
    <div className="space-y-6">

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
              onClick={() => { setInputMode('file'); setApiError(null); }}
              className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                inputMode === 'file'
                  ? 'border-primary-600 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              Upload File
            </button>
            <button
              onClick={() => { setInputMode('paste'); setApiError(null); }}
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
              <FileUpload onFileSelect={handleFileSelect} disabled={loading} />
            ) : (
              <PasteInput value={pastedText} onChange={setPastedText} disabled={loading} />
            )}

            {/* API Error */}
            {apiError && (
              <Alert type="error" className="mt-4" dismissible onDismiss={() => setApiError(null)}>
                {apiError}
              </Alert>
            )}

            <div className="flex justify-end mt-6">
              <Button
                variant="primary"
                onClick={handleInputNext}
                disabled={!canProceedFromInput || loading}
                loading={loading}
              >
                {loading ? 'Processing…' : 'Continue to Preview'}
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
              {totalRows.toLocaleString()} rows detected. Review the first 10 rows and confirm the email column.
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
              Adjust verification settings or use the defaults. Verifying{' '}
              <strong>{totalRows.toLocaleString()} emails</strong> from column{' '}
              <strong>{selectedColumn}</strong>.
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

          {verification.error && (
            <div className="space-y-3">
              <Alert type="error">
                {verification.error}
              </Alert>
              <div className="flex gap-3">
                <Button variant="outline" onClick={() => { verification.reset(); setStep(STEPS.CONFIG); }}>
                  Back to Config
                </Button>
                <Button variant="primary" onClick={handleReset}>
                  Start Over
                </Button>
              </div>
            </div>
          )}

          {!verification.error && (
            <ProgressTracker
              progress={verification.progress}
              onCancel={handleCancelVerification}
            />
          )}
        </div>
      )}

      {/* STEP 5 — RESULTS */}
      {step === STEPS.RESULTS && (
        <div className="space-y-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Verification Results</h2>
            <p className="text-sm text-gray-500 mt-1">
              Review the results, filter by classification, and download the clean file.
            </p>
          </div>

          <ResultsSummary counts={verification.progress.counts} total={totalRows} />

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
            jobId={verification.progress.jobId}
            counts={verification.progress.counts}
            onDownload={handleDownload}
            onReset={handleReset}
          />
        </div>
      )}
    </div>
  );
}
