/**
 * DataPreview — Shows a preview table of parsed emails.
 */

import React from 'react';

export default function DataPreview({ data, columns = [], selectedColumn, onColumnSelect }) {
  if (!data || data.length === 0) {
    return (
      <div className="text-center py-12 text-gray-400">
        <p>No data to preview</p>
      </div>
    );
  }

  const displayData = data.slice(0, 10); // Show first 10 rows

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-medium text-gray-700">
            Preview ({displayData.length} of {data.length.toLocaleString()} rows)
          </h3>
          {data.length > 10 && (
            <p className="text-xs text-gray-500 mt-0.5">
              Showing first 10 rows
            </p>
          )}
        </div>
      </div>

      {/* Table */}
      <div className="border border-gray-200 rounded-lg overflow-hidden">
        <div className="overflow-x-auto scrollbar-thin">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  #
                </th>
                {columns.map((col, idx) => (
                  <th
                    key={idx}
                    className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider"
                  >
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {displayData.map((row, rowIdx) => (
                <tr key={rowIdx} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-xs text-gray-400">
                    {rowIdx + 1}
                  </td>
                  {columns.map((col, colIdx) => (
                    <td key={colIdx} className="px-4 py-3 text-sm text-gray-900 font-mono">
                      {row[col] ?? <span className="text-gray-400 italic">—</span>}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
