/**
 * Layout — Page shell with header and main content area.
 */

import React from 'react';
import Header from './Header.jsx';

export default function Layout({ children }) {
  return (
    <div className="min-h-screen bg-surface-muted flex flex-col">
      <Header />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {children}
      </main>

      <footer className="border-t border-surface-border bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <p className="text-center text-xs text-gray-400">
            MailClean Pro v0.1.0 &mdash; &copy; 2026 Mavrix Technologies.
            All email data is processed temporarily and never stored.
          </p>
        </div>
      </footer>
    </div>
  );
}
