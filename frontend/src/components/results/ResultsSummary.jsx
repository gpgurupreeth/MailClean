/**
 * ResultsSummary — High-level count cards shown above the results table.
 */

import React from 'react';

const CARDS = [
  { key: 'valid',      label: 'Valid',       bg: 'bg-green-50',  border: 'border-green-200',  text: 'text-green-700',  numColor: 'text-green-600'  },
  { key: 'invalid',    label: 'Invalid',     bg: 'bg-red-50',    border: 'border-red-200',    text: 'text-red-700',    numColor: 'text-red-600'    },
  { key: 'duplicate',  label: 'Duplicates',  bg: 'bg-gray-50',   border: 'border-gray-200',   text: 'text-gray-600',   numColor: 'text-gray-600'   },
  { key: 'disposable', label: 'Disposable',  bg: 'bg-purple-50', border: 'border-purple-200', text: 'text-purple-700', numColor: 'text-purple-600' },
  { key: 'unknown',    label: 'Unknown',     bg: 'bg-gray-50',   border: 'border-gray-200',   text: 'text-gray-500',   numColor: 'text-gray-500'   },
  { key: 'risky',      label: 'Risky',       bg: 'bg-orange-50', border: 'border-orange-200', text: 'text-orange-700', numColor: 'text-orange-600' },
];

export default function ResultsSummary({ counts = {}, total = 0 }) {
  return (
    <div className="space-y-4">
      {/* Total */}
      <div className="flex items-baseline gap-2">
        <span className="text-2xl font-bold text-gray-900">
          {total.toLocaleString()}
        </span>
        <span className="text-sm text-gray-500">total records processed</span>
      </div>

      {/* Breakdown Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {CARDS.map(({ key, label, bg, border, text, numColor }) => (
          <div
            key={key}
            className={`${bg} ${border} border rounded-lg p-3 text-center`}
          >
            <p className={`text-2xl font-bold ${numColor}`}>
              {(counts[key] ?? 0).toLocaleString()}
            </p>
            <p className={`text-xs font-medium mt-0.5 ${text}`}>{label}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
