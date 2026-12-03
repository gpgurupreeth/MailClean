/**
 * DownloadPanel — Provides download links for clean and excluded export files.
 */

import React from 'react';
import Button from '../ui/Button.jsx';

function DownloadCard({ icon, title, description, includes, excludes, onDownload, loading = false, disabled = false }) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5 flex flex-col gap-4">
      <div className="flex items-start gap-3">
        <div className="w-10 h-10 bg-primary-50 rounded-lg flex items-center justify-center flex-shrink-0">
          {icon}
        </div>
        <div>
          <h4 className="text-sm font-semibold text-gray-900">{title}</h4>
          <p className="text-xs text-gray-500 mt-0.5">{description}</p>
        </div>
      </div>

      {/* Includes / Excludes */}
      <div className="space-y-2 text-xs">
        {includes && (
          <div className="flex items-start gap-2">
            <span className="mt-0.5 text-green-500 font-bold">+</span>
            <span className="text-gray-600"><span className="font-medium text-gray-800">Includes:</span> {includes}</span>
          </div>
        )}
        {excludes && (
          <div className="flex items-start gap-2">
            <span className="mt-0.5 text-red-400 font-bold">-</span>
            <span className="text-gray-600"><span className="font-medium text-gray-800">Excludes:</span> {excludes}</span>
          </div>
        )}
      </div>

      {/* Download Buttons */}
      <div className="flex gap-2 mt-auto">
        <Button
          variant="primary"
          size="sm"
          loading={loading}
          disabled={disabled}
          onClick={() => onDownload?.('csv')}
          className="flex-1"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          CSV
        </Button>
        <Button
          variant="outline"
          size="sm"
          loading={loading}
          disabled={disabled}
          onClick={() => onDownload?.('xlsx')}
          className="flex-1"
        >
          <svg className="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          Excel
        </Button>
      </div>
    </div>
  );
}

export default function DownloadPanel({ jobId, counts = {}, onDownload, onReset }) {
  return (
    <div className="space-y-5">
      {/* Summary banner */}
      <div className="bg-green-50 border border-green-200 rounded-xl p-4">
        <div className="flex items-center gap-3">
          <svg className="w-6 h-6 text-green-600 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <div>
            <p className="text-sm font-semibold text-green-800">
              Verification complete — {(counts.valid ?? 0).toLocaleString()} clean addresses ready
            </p>
            <p className="text-xs text-green-700 mt-0.5">
              Download the clean file or the full report with all classifications.
            </p>
          </div>
        </div>
      </div>

      {/* Download Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <DownloadCard
          icon={
            <svg className="w-5 h-5 text-primary-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          }
          title="Clean Email List"
          description="Verified, deliverable addresses only."
          includes="Valid addresses"
          excludes="Invalid, Duplicate, Disposable, Unknown, Risky"
          onDownload={(fmt) => onDownload?.('clean', fmt)}
          disabled={!jobId}
        />

        <DownloadCard
          icon={
            <svg className="w-5 h-5 text-orange-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          }
          title="Excluded Records Report"
          description="All addresses that did not make it into the clean list, with reasons."
          includes="Invalid, Duplicate, Disposable, Unknown, Risky"
          excludes="Valid addresses"
          onDownload={(fmt) => onDownload?.('excluded', fmt)}
          disabled={!jobId}
        />
      </div>

      {/* Warning about unknown/risky */}
      <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-xs text-amber-800">
        <span className="font-semibold">Important: </span>
        Unknown and Risky addresses are excluded from the clean list. They are included in the excluded report so you can review them separately. Never mix unverified addresses into a production email campaign.
      </div>

      {/* Start over */}
      <div className="flex justify-center pt-2">
        <button
          type="button"
          onClick={onReset}
          className="text-sm text-gray-500 hover:text-primary-600 transition-colors"
        >
          Verify another file
        </button>
      </div>
    </div>
  );
}
