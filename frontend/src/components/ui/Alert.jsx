/**
 * Alert — Informational, warning, error, and success banners.
 */

import React from 'react';

const STYLES = {
  info:    { wrapper: 'bg-blue-50 border-blue-200 text-blue-800',   icon: 'text-blue-500' },
  success: { wrapper: 'bg-green-50 border-green-200 text-green-800', icon: 'text-green-500' },
  warning: { wrapper: 'bg-yellow-50 border-yellow-200 text-yellow-800', icon: 'text-yellow-500' },
  error:   { wrapper: 'bg-red-50 border-red-200 text-red-800',      icon: 'text-red-500' },
};

const ICONS = {
  info: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
      d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
  ),
  success: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
      d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
  ),
  warning: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
      d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
  ),
  error: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
      d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" />
  ),
};

export default function Alert({ type = 'info', title, children, onDismiss, className = '' }) {
  const s = STYLES[type] ?? STYLES.info;

  return (
    <div className={`flex items-start gap-3 p-4 rounded-lg border ${s.wrapper} ${className}`} role="alert">
      <svg className={`w-5 h-5 mt-0.5 flex-shrink-0 ${s.icon}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        {ICONS[type]}
      </svg>
      <div className="flex-1 min-w-0">
        {title && <p className="font-semibold text-sm mb-0.5">{title}</p>}
        <div className="text-sm">{children}</div>
      </div>
      {onDismiss && (
        <button
          onClick={onDismiss}
          className={`flex-shrink-0 p-0.5 rounded hover:bg-black/10 transition-colors ${s.icon}`}
          aria-label="Dismiss"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      )}
    </div>
  );
}
