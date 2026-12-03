/**
 * ColumnSelector — Radio buttons to select which column contains email addresses.
 */

import React from 'react';

export default function ColumnSelector({ columns = [], selectedColumn, onSelect }) {
  if (columns.length === 0) {
    return null;
  }

  // Auto-detect possible email column
  const likelyEmailColumn = columns.find((col) =>
    /email|e-mail|mail|correo|contact/i.test(col)
  );

  return (
    <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
      <h3 className="text-sm font-medium text-blue-900 mb-3">
        Select Email Column
      </h3>
      <p className="text-xs text-blue-700 mb-3">
        Choose which column contains the email addresses you want to verify.
      </p>

      <div className="space-y-2">
        {columns.map((col, idx) => {
          const isSelected = selectedColumn === col;
          const isLikely = !selectedColumn && col === likelyEmailColumn;

          return (
            <label
              key={idx}
              className={`
                flex items-center gap-3 p-3 rounded-lg border cursor-pointer transition-all
                ${isSelected
                  ? 'bg-primary-50 border-primary-500 ring-2 ring-primary-500/20'
                  : 'bg-white border-gray-200 hover:border-primary-300'
                }
              `}
            >
              <input
                type="radio"
                name="email-column"
                value={col}
                checked={isSelected}
                onChange={() => onSelect(col)}
                className="w-4 h-4 text-primary-600 focus:ring-primary-500 cursor-pointer"
              />
              <span className="flex-1 text-sm font-medium text-gray-900">
                {col}
              </span>
              {isLikely && !selectedColumn && (
                <span className="text-xs text-primary-600 font-medium">
                  Recommended
                </span>
              )}
            </label>
          );
        })}
      </div>
    </div>
  );
}
