/**
 * MainWorkflow — full 5-step workflow wired to live backend APIs.
 * UI redesigned to match the MailClean Pro mockup.
 */
import React, { useState, useCallback, useEffect } from 'react';
import Layout from '../components/layout/Layout.jsx';
import Alert from '../components/ui/Alert.jsx';
import Button from '../components/ui/Button.jsx';
import { uploadFile, pasteEmails, getPreview } from '../services/api.js';
import { useVerification } from '../hooks/useVerification.js';

// ─── step ids ────────────────────────────────────────────────────────────────
const STEPS = { INPUT: 'input', PREVIEW: 'preview', CONFIG: 'config', PROCESSING: 'processing', RESULTS: 'results' };

// ─── tiny helpers ─────────────────────────────────────────────────────────────
function pct(n, total) { return total > 0 ? Math.round((n / total) * 100) : 0; }

// ─── STATUS meta ──────────────────────────────────────────────────────────────
const STATUS_META = {
  valid:      { label: 'Valid',      color: 'text-green-600',  bg: 'bg-green-50',   border: 'border-green-200',  dot: 'bg-green-500',   icon: '✓' },
  invalid:    { label: 'Invalid',    color: 'text-red-600',    bg: 'bg-red-50',     border: 'border-red-200',    dot: 'bg-red-500',     icon: '✗' },
  duplicate:  { label: 'Duplicate',  color: 'text-gray-500',   bg: 'bg-gray-50',    border: 'border-gray-200',   dot: 'bg-gray-400',    icon: '⊡' },
  disposable: { label: 'Disposable', color: 'text-purple-600', bg: 'bg-purple-50',  border: 'border-purple-200', dot: 'bg-purple-500',  icon: '⊘' },
  unknown:    { label: 'Unknown',    color: 'text-gray-400',   bg: 'bg-gray-50',    border: 'border-gray-200',   dot: 'bg-gray-300',    icon: '?' },
  risky:      { label: 'Risky',      color: 'text-orange-600', bg: 'bg-orange-50',  border: 'border-orange-200', dot: 'bg-orange-500',  icon: '!' },
};

// ─────────────────────────────────────────────────────────────────────────────
export default function MainWorkflow() {
  const [step, setStep]           = useState(STEPS.INPUT);
  const [inputMode, setInputMode] = useState('file');
  const [selectedFile, setSelectedFile] = useState(null);
  const [pastedText, setPastedText]     = useState('');
  const [loading, setLoading]     = useState(false);
  const [apiError, setApiError]   = useState(null);
  const [inputId, setInputId]     = useState(null);
  const [previewData, setPreviewData]   = useState([]);
  const [columns, setColumns]     = useState([]);
  const [selectedColumn, setSelectedColumn] = useState(null);
  const [totalRows, setTotalRows] = useState(0);
  const [fileName, setFileName]   = useState('');
  const [fileSize, setFileSize]   = useState('');
  const [config, setConfig]       = useState({ excludeDisposable: true, checkDns: true, keepUnknown: true });
  const [filter, setFilter]       = useState('all');
  const [search, setSearch]       = useState('');
  const [dragActive, setDragActive] = useState(false);
  const fileInputRef = React.useRef(null);

  const verification = useVerification();

  // ── input step ──────────────────────────────────────────────────────────────
  const handleFileSelect = useCallback((file) => {
    if (!file) return;
    const ext = file.name.slice(file.name.lastIndexOf('.')).toLowerCase();
    if (!['.csv', '.xlsx'].includes(ext)) {
      setApiError('Unsupported file type. Please upload a CSV or XLSX file.');
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setApiError('File exceeds the 10 MB limit.');
      return;
    }
    setSelectedFile(file);
    setFileName(file.name);
    setFileSize((file.size / 1024).toFixed(0) + ' KB');
    setApiError(null);
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault(); setDragActive(false);
    handleFileSelect(e.dataTransfer.files?.[0]);
  }, [handleFileSelect]);

  const handleInputNext = async () => {
    setApiError(null); setLoading(true);
    try {
      if (inputMode === 'file') {
        const up = await uploadFile(selectedFile);
        const pv = await getPreview(up.input_id);
        setInputId(up.input_id);
        setTotalRows(up.total_rows);
        setColumns(pv.metadata.detected_columns.map(c => c.name));
        setSelectedColumn(up.suggested_email_column || null);
        setPreviewData(pv.preview_rows.map(r => r.raw_data));
      } else {
        const pp = await pasteEmails(pastedText);
        const pv = await getPreview(pp.input_id);
        setInputId(pp.input_id);
        setTotalRows(pp.total_emails);
        setColumns(['email']); setSelectedColumn('email');
        setPreviewData(pv.preview_rows.map(r => r.raw_data));
        setFileName('Pasted emails'); setFileSize('');
      }
      setStep(STEPS.PREVIEW);
    } catch (e) {
      setApiError(e.message || 'Failed to process input.');
    } finally { setLoading(false); }
  };

  // ── verification ────────────────────────────────────────────────────────────
  const handleStartVerification = async () => {
    setStep(STEPS.PROCESSING);
    await verification.start(inputId, {
      emailColumn: selectedColumn,
      checkDns: config.checkDns,
      excludeDisposable: config.excludeDisposable,
      keepUnknown: config.keepUnknown,
    });
  };

  useEffect(() => {
    if (verification.progress.status === 'completed' && step === STEPS.PROCESSING) {
      setStep(STEPS.RESULTS);
    }
  }, [verification.progress.status, step]);

  const handleReset = () => {
    setStep(STEPS.INPUT); setSelectedFile(null); setPastedText('');
    setInputId(null); setPreviewData([]); setColumns([]); setSelectedColumn(null);
    setTotalRows(0); setFileName(''); setFileSize('');
    setFilter('all'); setSearch(''); setApiError(null); verification.reset();
  };

  const handleDownload = (type, format) => {
    const jobId = verification.progress.jobId;
    if (!jobId) return;
    const base = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    window.open(`${base}/api/v1/download/${jobId}/${type}.${format}`, '_blank');
  };

  // ── derived ─────────────────────────────────────────────────────────────────
  const canProceed = (inputMode === 'file' && selectedFile) || (inputMode === 'paste' && pastedText.trim());
  const filteredResults = verification.results.filter(r => {
    const mf = filter === 'all' || r.status === filter;
    const ms = !search || r.email.toLowerCase().includes(search.toLowerCase());
    return mf && ms;
  });

  // header right slot
  const headerRight = step !== STEPS.INPUT ? (
    <button onClick={handleReset}
      className="flex items-center gap-1.5 px-3 py-1.5 border border-gray-500 rounded-md text-gray-300 hover:text-white hover:border-gray-300 text-xs font-medium transition-colors">
      <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
      </svg>
      Start Over
    </button>
  ) : null;

  // ── render ───────────────────────────────────────────────────────────────────
  return (
    <Layout currentStep={step} headerRight={headerRight}>

      {/* ════════════════════════════ STEP 1 — INPUT ════════════════════════════ */}
      {step === STEPS.INPUT && (
        <div className="max-w-2xl mx-auto space-y-8">
          {/* Hero text */}
          <div className="text-center space-y-3 pt-4">
            <h1 className="text-4xl font-black text-gray-900">
              MailClean <span className="text-primary-600">Pro</span>
            </h1>
            <p className="text-lg font-medium text-gray-600">Verify. Clean. Download.</p>
            <p className="text-sm text-gray-400">Upload your email list and get a clean, verified dataset in minutes.</p>
          </div>

          {/* Mode toggle */}
          <div className="flex rounded-xl overflow-hidden border border-gray-200 shadow-sm">
            <button onClick={() => { setInputMode('file'); setApiError(null); }}
              className={`flex-1 flex items-center justify-center gap-2 py-3 text-sm font-semibold transition-colors
                ${inputMode === 'file' ? 'bg-primary-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'}`}>
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
              </svg>
              Upload File
            </button>
            <button onClick={() => { setInputMode('paste'); setApiError(null); }}
              className={`flex-1 flex items-center justify-center gap-2 py-3 text-sm font-semibold transition-colors
                ${inputMode === 'paste' ? 'bg-primary-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'}`}>
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
              Paste Emails
            </button>
          </div>

          {/* File upload drop zone */}
          {inputMode === 'file' && (
            <div className="bg-white rounded-2xl border border-gray-200 shadow-sm overflow-hidden">
              <div
                onDragEnter={e => { e.preventDefault(); setDragActive(true); }}
                onDragOver={e => { e.preventDefault(); setDragActive(true); }}
                onDragLeave={() => setDragActive(false)}
                onDrop={handleDrop}
                onClick={() => !selectedFile && fileInputRef.current?.click()}
                className={`m-4 border-2 border-dashed rounded-xl p-10 text-center transition-colors cursor-pointer
                  ${dragActive ? 'border-primary-500 bg-primary-50' : 'border-gray-300 hover:border-primary-400 hover:bg-gray-50'}`}>
                <input ref={fileInputRef} type="file" accept=".csv,.xlsx" className="hidden"
                  onChange={e => handleFileSelect(e.target.files?.[0])} />

                {selectedFile ? (
                  <div className="flex items-center justify-between gap-4">
                    <div className="flex items-center gap-3 text-left">
                      <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center flex-shrink-0">
                        <svg className="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                            d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                      </div>
                      <div>
                        <p className="text-sm font-semibold text-gray-800">{fileName}</p>
                        <p className="text-xs text-gray-500">{fileSize}</p>
                      </div>
                    </div>
                    <button onClick={e => { e.stopPropagation(); setSelectedFile(null); setFileName(''); setFileSize(''); }}
                      className="text-xs text-red-500 hover:text-red-700 font-medium flex-shrink-0">Remove</button>
                  </div>
                ) : (
                  <>
                    <div className="w-14 h-14 bg-primary-50 rounded-full flex items-center justify-center mx-auto mb-4">
                      <svg className="w-7 h-7 text-primary-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                          d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                      </svg>
                    </div>
                    <p className="text-sm text-gray-600 font-medium mb-1">Drag and drop your CSV or XLSX file here</p>
                    <p className="text-xs text-gray-400 mb-4">or</p>
                    <div className="inline-flex items-center gap-2 px-5 py-2.5 bg-navy-900 text-white rounded-lg text-sm font-semibold hover:bg-navy-800 transition-colors">
                      Browse Files
                    </div>
                    <p className="text-xs text-gray-400 mt-4">Supported formats: CSV, XLSX &nbsp;|&nbsp; Max file size: 10MB</p>
                  </>
                )}
              </div>
            </div>
          )}

          {/* Paste area */}
          {inputMode === 'paste' && (
            <div className="bg-white rounded-2xl border border-gray-200 shadow-sm p-5 space-y-3">
              <label className="block text-sm font-semibold text-gray-700">Paste Email Addresses</label>
              <textarea
                value={pastedText}
                onChange={e => { setPastedText(e.target.value); setApiError(null); }}
                rows={8}
                placeholder={`alice@company.com\nbob@example.org, charlie@test.com\ndiana@business.net`}
                className="w-full border border-gray-300 rounded-lg px-3 py-2.5 text-sm text-gray-800 placeholder:text-gray-400 resize-y focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              />
              <div className="flex justify-between text-xs text-gray-400">
                <span>Separate by newline, comma, or semicolon</span>
                {pastedText.trim() && (
                  <span className="text-primary-600 font-medium">
                    {pastedText.split(/[\n,;]+/).filter(s => s.trim()).length} emails detected
                  </span>
                )}
              </div>
            </div>
          )}

          {apiError && (
            <Alert type="error" dismissible onDismiss={() => setApiError(null)}>{apiError}</Alert>
          )}

          <button
            onClick={handleInputNext}
            disabled={!canProceed || loading}
            className="w-full py-3.5 bg-primary-600 hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold rounded-xl transition-colors text-sm shadow-sm">
            {loading ? 'Processing…' : 'Continue →'}
          </button>
        </div>
      )}

      {/* ═══════════════════════════ STEP 2 — PREVIEW ═══════════════════════════ */}
      {step === STEPS.PREVIEW && (
        <div className="space-y-5">
          {/* File summary bar */}
          <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5">
            <div className="flex flex-wrap items-start gap-6">
              {/* File icon + name */}
              <div className="flex items-center gap-3 flex-1 min-w-0">
                <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center flex-shrink-0">
                  <svg className="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                      d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                </div>
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-gray-900 truncate">{fileName}</p>
                  {fileSize && <p className="text-xs text-gray-500">({fileSize})</p>}
                </div>
              </div>
              {/* Stats */}
              <div className="flex gap-8">
                <div>
                  <p className="text-xs text-gray-500 font-medium uppercase tracking-wide">Total Records</p>
                  <p className="text-2xl font-black text-gray-900">{totalRows.toLocaleString()}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-500 font-medium uppercase tracking-wide">Detected Columns</p>
                  <p className="text-2xl font-black text-gray-900">{columns.length}</p>
                </div>
              </div>
              {/* Issues hint */}
              {previewData.some(row => {
                const val = row[selectedColumn] || '';
                return val && !val.includes('@');
              }) && (
                <div className="bg-blue-50 border border-blue-200 rounded-lg px-4 py-3 text-xs text-blue-800 max-w-xs">
                  <p className="font-semibold mb-1">ℹ Found Issues</p>
                  <p>Some rows may have invalid email format</p>
                </div>
              )}
            </div>
          </div>

          {/* File Preview */}
          <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
            <div className="px-5 pt-5 pb-3">
              <h2 className="text-base font-semibold text-gray-900 mb-4">File Preview</h2>

              {/* Column selector */}
              {columns.length > 1 && (
                <div className="mb-4">
                  <label className="block text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1.5">
                    Select Email Column
                  </label>
                  <select
                    value={selectedColumn || ''}
                    onChange={e => setSelectedColumn(e.target.value)}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2.5 text-sm text-gray-800 focus:outline-none focus:ring-2 focus:ring-primary-500 bg-white">
                    {columns.map(c => <option key={c} value={c}>{c}</option>)}
                  </select>
                </div>
              )}
            </div>

            {/* Preview table */}
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead className="bg-gray-50 border-y border-gray-200">
                  <tr>
                    {columns.map(col => (
                      <th key={col}
                        className={`px-5 py-2.5 text-left text-xs font-semibold uppercase tracking-wide
                          ${col === selectedColumn ? 'text-primary-700 bg-primary-50' : 'text-gray-500'}`}>
                        {col}
                        {col === selectedColumn && (
                          <span className="ml-1.5 inline-flex items-center px-1.5 py-0.5 rounded text-xs bg-primary-100 text-primary-700 font-medium normal-case tracking-normal">email</span>
                        )}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {previewData.map((row, i) => (
                    <tr key={i} className="hover:bg-gray-50">
                      {columns.map(col => (
                        <td key={col} className={`px-5 py-3 text-sm
                          ${col === selectedColumn ? 'font-mono text-gray-900' : 'text-gray-600'}`}>
                          {row[col] || <span className="text-gray-300">—</span>}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex justify-between items-center px-5 py-4 border-t border-gray-200">
              <button onClick={() => setStep(STEPS.INPUT)}
                className="flex items-center gap-1.5 px-4 py-2 border border-gray-300 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-50 transition-colors">
                ← Back
              </button>
              <button
                onClick={() => selectedColumn && setStep(STEPS.CONFIG)}
                disabled={!selectedColumn}
                className="flex items-center gap-1.5 px-5 py-2.5 bg-primary-600 hover:bg-primary-700 disabled:opacity-50 text-white font-semibold rounded-lg text-sm transition-colors">
                Continue to Verification →
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ════════════════════════════ STEP 3 — CONFIG ════════════════════════════ */}
      {step === STEPS.CONFIG && (
        <div className="space-y-5 max-w-2xl mx-auto">
          <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6 space-y-5">
            <div>
              <h2 className="text-lg font-bold text-gray-900">Verification Settings</h2>
              <p className="text-sm text-gray-500 mt-1">
                Verifying <strong>{totalRows.toLocaleString()}</strong> emails from column <strong>{selectedColumn}</strong>.
              </p>
            </div>

            <div className="divide-y divide-gray-100">
              {[
                { key: 'excludeDisposable', label: 'Exclude Disposable Domains', desc: 'Remove addresses from known throwaway email providers (mailinator, guerrillamail, etc.)' },
                { key: 'checkDns',          label: 'Check DNS & MX Records',      desc: 'Verify domain exists and can receive email. Disabling this makes verification much faster.' },
                { key: 'keepUnknown',       label: 'Keep Unknown Results',         desc: 'Include emails that could not be fully verified in the clean output.' },
              ].map(({ key, label, desc }) => (
                <div key={key} className="flex items-center justify-between gap-4 py-4">
                  <div>
                    <p className="text-sm font-medium text-gray-900">{label}</p>
                    <p className="text-xs text-gray-500 mt-0.5">{desc}</p>
                  </div>
                  <button
                    role="switch" aria-checked={config[key]}
                    onClick={() => setConfig(c => ({ ...c, [key]: !c[key] }))}
                    className={`relative inline-flex h-6 w-11 flex-shrink-0 rounded-full transition-colors focus:outline-none
                      ${config[key] ? 'bg-primary-600' : 'bg-gray-200'}`}>
                    <span className={`pointer-events-none inline-block h-5 w-5 m-0.5 rounded-full bg-white shadow transition-transform
                      ${config[key] ? 'translate-x-5' : 'translate-x-0'}`} />
                  </button>
                </div>
              ))}
            </div>

            <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-xs text-amber-800">
              <strong>Note:</strong> DNS checks verify MX records but cannot confirm individual mailbox existence.
            </div>
          </div>

          <div className="flex justify-between">
            <button onClick={() => setStep(STEPS.PREVIEW)}
              className="px-4 py-2.5 border border-gray-300 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-50 transition-colors">
              ← Back
            </button>
            <button onClick={handleStartVerification}
              className="px-6 py-2.5 bg-primary-600 hover:bg-primary-700 text-white font-semibold rounded-lg text-sm transition-colors shadow-sm">
              Start Verification →
            </button>
          </div>
        </div>
      )}

      {/* ══════════════════════════ STEP 4 — PROCESSING ══════════════════════════ */}
      {step === STEPS.PROCESSING && (
        <div className="max-w-2xl mx-auto space-y-5">
          {verification.error ? (
            <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-8 text-center space-y-4">
              <div className="w-14 h-14 bg-red-100 rounded-full flex items-center justify-center mx-auto">
                <svg className="w-7 h-7 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </div>
              <p className="text-base font-semibold text-gray-900">Verification Failed</p>
              <p className="text-sm text-gray-500">{verification.error}</p>
              <div className="flex justify-center gap-3">
                <button onClick={() => { verification.reset(); setStep(STEPS.CONFIG); }}
                  className="px-4 py-2 border border-gray-300 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-50">
                  Back to Config
                </button>
                <button onClick={handleReset}
                  className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm font-semibold hover:bg-primary-700">
                  Start Over
                </button>
              </div>
            </div>
          ) : (
            <ProcessingPanel progress={verification.progress} onCancel={() => { verification.cancel(); setStep(STEPS.CONFIG); }} />
          )}
        </div>
      )}

      {/* ══════════════════════════ STEP 5 — RESULTS ═════════════════════════════ */}
      {step === STEPS.RESULTS && (
        <ResultsPage
          counts={verification.progress.counts}
          total={verification.progress.total}
          results={filteredResults}
          allResults={verification.results}
          filter={filter}
          search={search}
          onFilterChange={setFilter}
          onSearchChange={setSearch}
          onDownload={handleDownload}
          onReset={handleReset}
        />
      )}
    </Layout>
  );
}

// ─── ProcessingPanel ──────────────────────────────────────────────────────────
function ProcessingPanel({ progress, onCancel }) {
  const { status, total = 0, processed = 0, counts = {} } = progress;
  const percent = pct(processed, total);
  const isRunning = status === 'running';

  // Elapsed timer
  const [elapsed, setElapsed] = React.useState(0);
  React.useEffect(() => {
    if (!isRunning) return;
    const t = setInterval(() => setElapsed(e => e + 1), 1000);
    return () => clearInterval(t);
  }, [isRunning]);
  const elapsedStr = `${String(Math.floor(elapsed / 60)).padStart(2,'0')}:${String(elapsed % 60).padStart(2,'0')}`;

  // SVG circle progress
  const r = 54; const circ = 2 * Math.PI * r;
  const dash = circ * (1 - percent / 100);

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-8 space-y-7">
      {/* Circle + text */}
      <div className="flex flex-col sm:flex-row items-center gap-8">
        <div className="relative flex-shrink-0">
          <svg width="140" height="140" className="-rotate-90">
            <circle cx="70" cy="70" r={r} stroke="#e5e7eb" strokeWidth="10" fill="none" />
            <circle cx="70" cy="70" r={r} stroke="#2563eb" strokeWidth="10" fill="none"
              strokeDasharray={circ} strokeDashoffset={dash}
              strokeLinecap="round" style={{ transition: 'stroke-dashoffset 0.4s ease' }} />
          </svg>
          <div className="absolute inset-0 flex items-center justify-center">
            <span className="text-3xl font-black text-gray-900">{percent}%</span>
          </div>
        </div>
        <div className="text-center sm:text-left">
          <h3 className="text-xl font-bold text-gray-900">
            {isRunning ? 'Verifying Email Addresses...' : 'Verification Complete'}
          </h3>
          <p className="text-sm text-gray-500 mt-1">This may take a few minutes depending on file size.</p>
          {isRunning && (
            <button onClick={onCancel}
              className="mt-4 flex items-center gap-1.5 px-4 py-2 border border-gray-300 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-50 transition-colors">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
              Cancel Job
            </button>
          )}
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-3 gap-4">
        {[
          { icon: '📄', label: 'Total', value: total.toLocaleString(), sub: null },
          { icon: '✓',  label: 'Processed', value: processed.toLocaleString(), sub: null, color: 'text-green-600' },
          { icon: '⏱',  label: 'Elapsed', value: elapsedStr, sub: null },
        ].map(({ icon, label, value, color }) => (
          <div key={label} className="bg-gray-50 rounded-xl p-4 text-center border border-gray-100">
            <p className={`text-lg font-bold ${color || 'text-gray-900'}`}>{value}</p>
            <p className="text-xs text-gray-500 mt-0.5">{label}</p>
          </div>
        ))}
      </div>

      {/* Live classification bar */}
      <div className="flex flex-wrap gap-4 pt-2 border-t border-gray-100">
        {Object.entries(STATUS_META).map(([key, meta]) => (
          <div key={key} className="flex items-center gap-1.5">
            <span className={`w-2 h-2 rounded-full flex-shrink-0 ${meta.dot}`} />
            <span className="text-xs text-gray-600">{meta.label}</span>
            <span className="text-xs font-semibold text-gray-900">{(counts[key] ?? 0).toLocaleString()}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── ResultsPage ──────────────────────────────────────────────────────────────
function ResultsPage({ counts, total, results, allResults, filter, search, onFilterChange, onSearchChange, onDownload, onReset }) {
  const [page, setPage] = React.useState(1);
  const PER_PAGE = 10;
  const totalPages = Math.max(1, Math.ceil(results.length / PER_PAGE));
  const pageRows = results.slice((page - 1) * PER_PAGE, page * PER_PAGE);

  React.useEffect(() => { setPage(1); }, [filter, search]);

  return (
    <div className="space-y-5">
      {/* Summary cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {Object.entries(STATUS_META).map(([key, meta]) => {
          const n = counts[key] ?? 0;
          const p = pct(n, total);
          return (
            <div key={key} className={`${meta.bg} ${meta.border} border rounded-xl p-4 text-center cursor-pointer transition-transform hover:scale-105`}
              onClick={() => onFilterChange(filter === key ? 'all' : key)}>
              <div className="flex items-center justify-center gap-1.5 mb-1">
                <span className={`w-2 h-2 rounded-full ${meta.dot}`} />
                <span className={`text-xs font-semibold ${meta.color}`}>{meta.label}</span>
              </div>
              <p className={`text-2xl font-black ${meta.color}`}>{n.toLocaleString()}</p>
              <p className="text-xs text-gray-400 mt-0.5">{p}%</p>
            </div>
          );
        })}
      </div>

      {/* Table card */}
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
        {/* Toolbar */}
        <div className="flex flex-wrap gap-3 items-center p-4 border-b border-gray-200">
          {/* Search */}
          <div className="relative flex-1 min-w-48">
            <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <input type="text" value={search} onChange={e => onSearchChange(e.target.value)}
              placeholder="Search emails..."
              className="w-full pl-9 pr-4 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500" />
          </div>

          {/* Category dropdown */}
          <select value={filter} onChange={e => onFilterChange(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-700 focus:outline-none focus:ring-2 focus:ring-primary-500 bg-white">
            <option value="all">All Categories</option>
            {Object.entries(STATUS_META).map(([k, m]) => <option key={k} value={k}>{m.label}</option>)}
          </select>

          {/* Export */}
          <div className="flex items-center gap-2 ml-auto">
            <span className="text-xs text-gray-500">Export:</span>
            {[['clean','csv'], ['clean','xlsx'], ['all','csv']].map(([t, f]) => (
              <button key={`${t}${f}`} onClick={() => onDownload(t, f)}
                className="px-3 py-1.5 border border-gray-300 rounded-lg text-xs font-medium text-gray-600 hover:bg-gray-50 transition-colors">
                {t === 'clean' ? 'Clean' : 'All'} {f.toUpperCase()}
              </button>
            ))}
          </div>
        </div>

        {/* Table */}
        <div className="overflow-x-auto">
          <table className="min-w-full">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                {['Email Address', 'Status', 'Reason', 'Details'].map(h => (
                  <th key={h} className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {pageRows.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-5 py-12 text-center text-sm text-gray-400">
                    No results match your filter.
                  </td>
                </tr>
              ) : pageRows.map((row, i) => {
                const meta = STATUS_META[row.status] || STATUS_META.unknown;
                return (
                  <tr key={i} className="hover:bg-gray-50">
                    <td className="px-5 py-3 text-sm font-mono text-gray-900">{row.email}</td>
                    <td className="px-5 py-3">
                      <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold ${meta.bg} ${meta.color} border ${meta.border}`}>
                        <span className={`w-1.5 h-1.5 rounded-full ${meta.dot}`} />
                        {meta.label}
                      </span>
                    </td>
                    <td className="px-5 py-3 text-xs text-gray-600 max-w-xs truncate">{row.reason || '—'}</td>
                    <td className="px-5 py-3 text-xs text-gray-400">—</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex items-center justify-between px-5 py-3 border-t border-gray-200 bg-gray-50">
          <p className="text-xs text-gray-500">
            Showing {results.length === 0 ? 0 : (page - 1) * PER_PAGE + 1}–{Math.min(page * PER_PAGE, results.length)} of {results.length.toLocaleString()} results
          </p>
          <div className="flex items-center gap-1">
            <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}
              className="w-7 h-7 rounded border border-gray-300 flex items-center justify-center text-gray-500 hover:bg-gray-100 disabled:opacity-40 text-xs">‹</button>
            {/* Page numbers */}
            {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
              const pageNum = totalPages <= 5 ? i + 1 : (page <= 3 ? i + 1 : (page >= totalPages - 2 ? totalPages - 4 + i : page - 2 + i));
              return (
                <button key={pageNum} onClick={() => setPage(pageNum)}
                  className={`w-7 h-7 rounded border text-xs font-medium transition-colors
                    ${page === pageNum ? 'bg-primary-600 border-primary-600 text-white' : 'border-gray-300 text-gray-600 hover:bg-gray-100'}`}>
                  {pageNum}
                </button>
              );
            })}
            {totalPages > 5 && page < totalPages - 2 && <span className="text-gray-400 text-xs px-1">…</span>}
            {totalPages > 5 && page < totalPages - 2 && (
              <button onClick={() => setPage(totalPages)}
                className="w-7 h-7 rounded border border-gray-300 text-xs font-medium text-gray-600 hover:bg-gray-100">{totalPages}</button>
            )}
            <button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages}
              className="w-7 h-7 rounded border border-gray-300 flex items-center justify-center text-gray-500 hover:bg-gray-100 disabled:opacity-40 text-xs">›</button>
          </div>
        </div>
      </div>

      {/* Completion banner + download buttons */}
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6 text-center space-y-5">
        <div className="flex flex-col items-center gap-2">
          <div className="w-14 h-14 bg-green-100 rounded-full flex items-center justify-center">
            <svg className="w-7 h-7 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
            </svg>
          </div>
          <h3 className="text-xl font-bold text-gray-900">Verification Completed!</h3>
          <p className="text-sm text-gray-500">Your email list has been successfully processed.</p>
        </div>

        <div className="flex flex-wrap justify-center gap-3">
          <button onClick={() => onDownload('clean', 'csv')}
            className="flex items-center gap-2 px-5 py-3 bg-navy-900 hover:bg-navy-800 text-white font-semibold rounded-xl text-sm transition-colors shadow-sm">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Download Clean CSV
          </button>
          <button onClick={() => onDownload('clean', 'xlsx')}
            className="flex items-center gap-2 px-5 py-3 bg-navy-900 hover:bg-navy-800 text-white font-semibold rounded-xl text-sm transition-colors shadow-sm">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Download Clean Excel
          </button>
          <button onClick={() => onDownload('excluded', 'csv')}
            className="flex items-center gap-2 px-5 py-3 border-2 border-gray-300 hover:border-gray-400 text-gray-700 font-semibold rounded-xl text-sm transition-colors">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Download Excluded Records
          </button>
        </div>
      </div>
    </div>
  );
}
