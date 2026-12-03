/**
 * MailClean Pro — Root Application Component
 * Mavrix Technologies
 */

import React from 'react';
import './styles/index.css';

function App() {
  return (
    <div className="min-h-screen bg-surface-muted">
      {/* Header */}
      <header className="bg-navy-900 text-white shadow-lg">
        <div className="container mx-auto px-6 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold">MailClean Pro</h1>
              <p className="text-sm text-blue-200 mt-1">
                Bulk Email Verification & Cleaning Tool
              </p>
            </div>
            <div className="text-right">
              <p className="text-xs text-gray-300">Powered by</p>
              <p className="text-sm font-semibold text-blue-200">Mavrix Technologies</p>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main className="container mx-auto px-6 py-12">
        <div className="card p-12 text-center">
          <div className="max-w-2xl mx-auto">
            {/* Status Icon */}
            <div className="mb-6">
              <div className="inline-flex items-center justify-center w-20 h-20 bg-green-100 rounded-full">
                <svg 
                  className="w-10 h-10 text-green-600" 
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M5 13l4 4L19 7" 
                  />
                </svg>
              </div>
            </div>

            {/* Success Message */}
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              Application Running Successfully
            </h2>
            
            <p className="text-gray-600 mb-6">
              MailClean Pro is now operational. The frontend and backend foundation 
              has been established successfully.
            </p>

            {/* Environment Info */}
            <div className="grid grid-cols-2 gap-4 mb-8 text-left bg-surface-subtle p-6 rounded-lg">
              <div>
                <p className="text-xs text-gray-500 uppercase font-semibold mb-1">Frontend</p>
                <p className="text-sm text-gray-700">React + Vite + Tailwind CSS</p>
                <p className="text-xs text-gray-500 mt-1">Running on port 5173</p>
              </div>
              <div>
                <p className="text-xs text-gray-500 uppercase font-semibold mb-1">Backend</p>
                <p className="text-sm text-gray-700">Python + FastAPI</p>
                <p className="text-xs text-gray-500 mt-1">Running on port 8000</p>
              </div>
            </div>

            {/* Phase Info */}
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <p className="text-sm text-blue-800">
                <strong>Phase 1 — Project Foundation</strong>
              </p>
              <p className="text-xs text-blue-600 mt-1">
                Development environment configured. Ready for feature implementation.
              </p>
            </div>

            {/* API Documentation Link */}
            <div className="mt-8">
              <a 
                href="http://localhost:8000/api/docs" 
                target="_blank" 
                rel="noopener noreferrer"
                className="inline-flex items-center text-primary-600 hover:text-primary-700 font-medium"
              >
                View API Documentation
                <svg 
                  className="w-4 h-4 ml-2" 
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" 
                  />
                </svg>
              </a>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="container mx-auto px-6 py-6 text-center text-sm text-gray-500">
        <p>MailClean Pro v0.1.0 — © 2026 Mavrix Technologies</p>
      </footer>
    </div>
  );
}

export default App;
