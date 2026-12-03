/**
 * PasteInput — Large textarea for pasting email addresses.
 * Supports newline, comma and semicolon separators.
 */

import React, { useState, useCallback } from 'react';

// Quick local parse to count detected emails in the textarea
const countEmails = (text) => {
  if (!text.trim()) return 0;
  const parts = text.split(/[\n,;]+/);
  return parts
    .map((p) => p.trim())
    .filter((p) => p.length > 0 && p.includes('@'))
    .length;
};

export default function PasteInput({ value, onChange, disabled = false }) {
  const [focused, setFocused] = useState(false);
  const count = countEmails(value);

  const handleChange = useCallback((e) => {
    onChange?.(e.target.value);
  }, [onChange]);

  const handleClear = () => {
    onChange?.('');
  };

  return (
    <div className="space-y-2">
      <div className={`
        relative border rounded-xl bg-white transition-colors
        ${focused ? 'border-primary-500 ring-2 ring-primary-500/20' : 'border-gray-300'}
        ${disabled ? 'opacity-50' : ''}
      `}>
        <textarea
          value={value}
          onChange={handleChange}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          disabled={disabled}
          placeholder={`Paste email addresses here, one per line or separated by commas or semicolons.

Example:
alice@company.com
bob@example.org, charlie@domain.com
diana@business.net`}
          rows={8}
          className={`
            w-full px-4 py-3 bg-transparent rounded-xl resize-y
            text-sm text-gray-900 placeholder:text-gray-400
            focus:outline-none
            disabled:cursor-not-allowed
          `}
          aria-label="Paste email addresses"
        />

        {/* Character count / email count */}
        <div className="flex items-center justify-between px-4 py-2 border-t border-gray-100">
          <span className="text-xs text-gray-400">
            Separators: new line, comma, semicolon
          </span>
          <div className="flex items-center gap-3">
            {value && (
              <button
                type="button"
                onClick={handleClear}
                disabled={disabled}
                className="text-xs text-gray-400 hover:text-red-500 transition-colors"
              >
                Clear
              </button>
            )}
            <span className={`text-xs font-medium ${count > 0 ? 'text-primary-600' : 'text-gray-400'}`}>
              {count > 0 ? `${count.toLocaleString()} email${count === 1 ? '' : 's'} detected` : 'No emails detected'}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
