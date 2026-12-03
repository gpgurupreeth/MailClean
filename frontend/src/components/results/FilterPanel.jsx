/**
 * FilterPanel — Filter and search bar for the results table.
 */

import React from 'react';

const FILTER_OPTIONS = [
  { value: 'all',        label: 'All' },
  { value: 'valid',      label: 'Valid' },
  { value: 'invalid',    label: 'Invalid' },
  { value: 'duplicate',  label: 'Duplicate' },
  { value: 'disposable', label: 'Disposable' },
  { value: 'unknown',    label: 'Unknown' },
  { value: 'risky',      label: 'Risky' },
];

export default function FilterPanel({ filter, onFilterChange, search, onSearchChange }) {
  return (
    <div className="flex flex-col sm:flex-row gap-3">
      {/* Search */}
      <div className="relative flex-1">
        <div className="pointer-events-none absolute inset-y-0 left-3 flex items-center">
          <svg className="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>
        <input
          type="text"
          value={search}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder="Search email addresses..."
          className="w-full pl-9 pr-4 py-2 border border-gray-300 rounded-lg bg-white text-sm
                     focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          aria-label="Search emails"
        />
      </div>

      {/* Classification Filter */}
      <div className="flex items-center gap-1 overflow-x-auto pb-0.5 sm:pb-0">
        {FILTER_OPTIONS.map(({ value, label }) => (
          <button
            key={value}
            onClick={() => onFilterChange(value)}
            className={`
              flex-shrink-0 px-3 py-1.5 rounded-full text-xs font-medium
              transition-colors whitespace-nowrap
              ${filter === value
                ? 'bg-primary-600 text-white'
                : 'bg-white border border-gray-300 text-gray-600 hover:bg-gray-50'
              }
            `}
          >
            {label}
          </button>
        ))}
      </div>
    </div>
  );
}
