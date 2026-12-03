/**
 * ResultsTable — Displays detailed email verification results.
 * Supports filtering, search, sorting, pagination.
 */

import React, { useState, useMemo } from 'react';
import Badge from '../ui/Badge.jsx';
import Button from '../ui/Button.jsx';

const ROWS_PER_PAGE = 50;

export default function ResultsTable({ results = [] }) {
  const [currentPage, setCurrentPage] = useState(1);
  const [sortBy, setSortBy] = useState(null); // null | 'email' | 'status'
  const [sortAsc, setSortAsc] = useState(true);

  // Apply sorting
  const sortedResults = useMemo(() => {
    if (!sortBy) return results;

    const sorted = [...results];
    sorted.sort((a, b) => {
      let valA, valB;
      
      if (sortBy === 'email') {
        valA = a.email?.toLowerCase() ?? '';
        valB = b.email?.toLowerCase() ?? '';
      } else if (sortBy === 'status') {
        valA = a.status?.toLowerCase() ?? '';
        valB = b.status?.toLowerCase() ?? '';
      }

      if (valA < valB) return sortAsc ? -1 : 1;
      if (valA > valB) return sortAsc ? 1 : -1;
      return 0;
    });

    return sorted;
  }, [results, sortBy, sortAsc]);

  // Pagination
  const totalPages = Math.ceil(sortedResults.length / ROWS_PER_PAGE);
  const startIdx = (currentPage - 1) * ROWS_PER_PAGE;
  const endIdx = startIdx + ROWS_PER_PAGE;
  const pageResults = sortedResults.slice(startIdx, endIdx);

  const handleSort = (col) => {
    if (sortBy === col) {
      setSortAsc(!sortAsc);
    } else {
      setSortBy(col);
      setSortAsc(true);
    }
  };

  const SortIcon = ({ column }) => {
    if (sortBy !== column) return <span className="text-gray-300">↕</span>;
    return <span>{sortAsc ? '↑' : '↓'}</span>;
  };

  if (results.length === 0) {
    return (
      <div className="text-center py-16 text-gray-400 bg-white border border-gray-200 rounded-xl">
        <svg className="mx-auto w-12 h-12 mb-3 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
            d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
        <p className="text-sm">No results to display</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {/* Table */}
      <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
        <div className="overflow-x-auto scrollbar-thin">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider w-10">
                  #
                </th>
                <th
                  className="px-4 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider cursor-pointer hover:bg-gray-100 select-none"
                  onClick={() => handleSort('email')}
                >
                  <div className="flex items-center gap-1">
                    Email Address
                    <SortIcon column="email" />
                  </div>
                </th>
                <th
                  className="px-4 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider cursor-pointer hover:bg-gray-100 select-none"
                  onClick={() => handleSort('status')}
                >
                  <div className="flex items-center gap-1">
                    Status
                    <SortIcon column="status" />
                  </div>
                </th>
                <th className="px-4 py-3 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                  Reason
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {pageResults.map((row, idx) => (
                <tr key={startIdx + idx} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-xs text-gray-400">
                    {startIdx + idx + 1}
                  </td>
                  <td className="px-4 py-3 text-sm font-mono text-gray-900">
                    {row.email}
                  </td>
                  <td className="px-4 py-3 text-sm">
                    <Badge status={row.status} />
                  </td>
                  <td className="px-4 py-3 text-xs text-gray-600">
                    {row.reason ?? '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between px-1">
          <p className="text-xs text-gray-500">
            Showing {startIdx + 1} - {Math.min(endIdx, results.length)} of {results.length.toLocaleString()}
          </p>
          <div className="flex items-center gap-1">
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage === 1}
              onClick={() => setCurrentPage(currentPage - 1)}
            >
              Previous
            </Button>
            <span className="px-3 py-1 text-xs text-gray-600">
              Page {currentPage} of {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage === totalPages}
              onClick={() => setCurrentPage(currentPage + 1)}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
