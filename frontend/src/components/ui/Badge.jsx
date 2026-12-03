/**
 * Badge — Status badge for email classification results.
 * Uses both colour and text label for accessibility.
 */

import React from 'react';

export const CLASSIFICATION_LABELS = {
  valid:      'Valid',
  invalid:    'Invalid',
  duplicate:  'Duplicate',
  disposable: 'Disposable',
  unknown:    'Unknown',
  risky:      'Risky',
  'catch-all':'Catch-all',
};

const STYLES = {
  valid:       'bg-green-100 text-green-800 border-green-200',
  invalid:     'bg-red-100 text-red-800 border-red-200',
  duplicate:   'bg-gray-100 text-gray-700 border-gray-200',
  disposable:  'bg-purple-100 text-purple-800 border-purple-200',
  unknown:     'bg-gray-100 text-gray-500 border-gray-200',
  risky:       'bg-orange-100 text-orange-800 border-orange-200',
  'catch-all': 'bg-orange-100 text-orange-800 border-orange-200',
};

const DOTS = {
  valid:       'bg-green-500',
  invalid:     'bg-red-500',
  duplicate:   'bg-gray-400',
  disposable:  'bg-purple-500',
  unknown:     'bg-gray-400',
  risky:       'bg-orange-500',
  'catch-all': 'bg-orange-500',
};

export default function Badge({ status, className = '' }) {
  const key = status?.toLowerCase() ?? 'unknown';
  const style = STYLES[key] ?? STYLES.unknown;
  const dot   = DOTS[key]   ?? DOTS.unknown;
  const label = CLASSIFICATION_LABELS[key] ?? status;

  return (
    <span
      className={`
        inline-flex items-center gap-1.5 px-2.5 py-0.5
        rounded-full text-xs font-medium border
        ${style} ${className}
      `}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${dot}`} aria-hidden="true" />
      {label}
    </span>
  );
}
