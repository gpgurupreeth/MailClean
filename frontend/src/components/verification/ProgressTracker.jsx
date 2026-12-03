/**
 * ProgressTracker — Live progress display during email verification.
 * Receives progress data from the backend/job state; not a fake timer.
 */

import React from 'react';
import Button from '../ui/Button.jsx';
import Spinner from '../ui/Spinner.jsx';

const StatBox = ({ label, value, colorClass = 'text-gray-900' }) => (
  <div className="text-center p-3 bg-gray-50 rounded-lg">
    <p className={`text-xl font-bold ${colorClass}`}>
      {typeof value === 'number' ? value.toLocaleString() : value}
    </p>
    <p className="text-xs text-gray-500 mt-0.5">{label}</p>
  </div>
);

export default function ProgressTracker({ progress, onCancel, disabled = false }) {
  const {
    status,
    total = 0,
    processed = 0,
    counts = {},
  } = progress;

  const percent = total > 0 ? Math.min(100, Math.round((processed / total) * 100)) : 0;
  const remaining = total - processed;
  const isRunning  = status === 'running';
  const isDone     = status === 'completed';
  const isCancelled= status === 'cancelled';
  const isFailed   = status === 'failed';

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5 space-y-5">
      {/* Header Row */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {isRunning && <Spinner size="sm" className="text-primary-600" />}
          <span className="text-sm font-semibold text-gray-900">
            {isDone     ? 'Verification Complete'
             : isCancelled ? 'Cancelled'
             : isFailed ? 'Verification Failed'
             : isRunning ? 'Verifying...'
             : 'Preparing...'}
          </span>
        </div>

        {isRunning && onCancel && (
          <Button
            variant="outline"
            size="sm"
            onClick={onCancel}
            disabled={disabled}
          >
            Cancel
          </Button>
        )}
      </div>

      {/* Progress Bar */}
      <div>
        <div className="flex justify-between text-xs text-gray-500 mb-1.5">
          <span>{processed.toLocaleString()} / {total.toLocaleString()} processed</span>
          <span>{percent}%</span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-2.5 overflow-hidden">
          <div
            className={`h-2.5 rounded-full transition-all duration-300 ${
              isDone ? 'bg-green-500'
              : isCancelled ? 'bg-gray-400'
              : isFailed ? 'bg-red-500'
              : 'bg-primary-600'
            }`}
            style={{ width: `${percent}%` }}
            role="progressbar"
            aria-valuenow={percent}
            aria-valuemin={0}
            aria-valuemax={100}
          />
        </div>
        {isRunning && remaining > 0 && (
          <p className="text-xs text-gray-400 mt-1 text-right">
            {remaining.toLocaleString()} remaining
          </p>
        )}
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
        <StatBox label="Valid"       value={counts.valid       ?? 0} colorClass="text-green-600" />
        <StatBox label="Invalid"     value={counts.invalid     ?? 0} colorClass="text-red-600" />
        <StatBox label="Duplicate"   value={counts.duplicate   ?? 0} colorClass="text-gray-500" />
        <StatBox label="Disposable"  value={counts.disposable  ?? 0} colorClass="text-purple-600" />
        <StatBox label="Unknown"     value={counts.unknown     ?? 0} colorClass="text-gray-400" />
        <StatBox label="Risky"       value={counts.risky       ?? 0} colorClass="text-orange-600" />
      </div>

      {/* Failure Message */}
      {isFailed && (
        <p className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3">
          Verification failed due to an error. Please try again.
        </p>
      )}
    </div>
  );
}
