/**
 * ConfigPanel — Verification configuration with sensible defaults.
 * Only exposes options that are meaningful to non-technical users.
 */

import React from 'react';

function Toggle({ checked, onChange, disabled = false }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      className={`
        relative inline-flex h-5 w-9 flex-shrink-0 rounded-full border-2 border-transparent
        cursor-pointer transition-colors ease-in-out duration-200
        focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2
        disabled:opacity-50 disabled:cursor-not-allowed
        ${checked ? 'bg-primary-600' : 'bg-gray-200'}
      `}
    >
      <span
        className={`
          pointer-events-none inline-block h-4 w-4 rounded-full bg-white shadow
          transition ease-in-out duration-200
          ${checked ? 'translate-x-4' : 'translate-x-0'}
        `}
      />
    </button>
  );
}

function ConfigRow({ label, description, value, onChange, disabled = false }) {
  return (
    <div className="flex items-start justify-between gap-4 py-3">
      <div className="flex-1">
        <p className="text-sm font-medium text-gray-900">{label}</p>
        <p className="text-xs text-gray-500 mt-0.5">{description}</p>
      </div>
      <div className="flex-shrink-0 mt-0.5">
        <Toggle checked={value} onChange={onChange} disabled={disabled} />
      </div>
    </div>
  );
}

export default function ConfigPanel({ config, onChange, disabled = false }) {
  const update = (key, val) => onChange({ ...config, [key]: val });

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5">
      <h3 className="text-sm font-semibold text-gray-900 mb-1">
        Verification Options
      </h3>
      <p className="text-xs text-gray-500 mb-4">
        Defaults work well for most use cases.
      </p>

      <div className="divide-y divide-gray-100">
        <ConfigRow
          label="Exclude Disposable Domains"
          description="Remove addresses from known temporary or throwaway email providers."
          value={config.excludeDisposable}
          onChange={(v) => update('excludeDisposable', v)}
          disabled={disabled}
        />

        <ConfigRow
          label="Check DNS Records"
          description="Verify that the email domain has valid DNS and mail exchange records."
          value={config.checkDns}
          onChange={(v) => update('checkDns', v)}
          disabled={disabled}
        />

        <ConfigRow
          label="Separate Unknown Results"
          description="Keep emails that could not be fully verified in a separate section rather than discarding them."
          value={config.keepUnknown}
          onChange={(v) => update('keepUnknown', v)}
          disabled={disabled}
        />
      </div>

      {/* Informational note */}
      <div className="mt-4 p-3 bg-amber-50 border border-amber-200 rounded-lg">
        <p className="text-xs text-amber-800">
          <span className="font-semibold">Note: </span>
          Verification checks DNS and MX records but cannot guarantee individual
          mailbox existence. Classify uncertain results as Unknown rather than Valid.
        </p>
      </div>
    </div>
  );
}
