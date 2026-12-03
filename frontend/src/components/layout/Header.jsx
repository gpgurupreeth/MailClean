/**
 * Header — Mavrix Technologies branding + product name.
 */

import React from 'react';

export default function Header() {
  return (
    <header className="bg-navy-900 shadow-lg">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16 sm:h-20">
          {/* Brand */}
          <div className="flex items-center gap-3">
            {/* Logo Icon */}
            <div className="flex-shrink-0">
              <div className="w-8 h-8 sm:w-10 sm:h-10 bg-primary-500 rounded-lg flex items-center justify-center">
                <svg className="w-5 h-5 sm:w-6 sm:h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
            </div>

            {/* Product Name */}
            <div>
              <h1 className="text-white font-bold text-lg sm:text-xl leading-tight">
                MailClean Pro
              </h1>
              <p className="text-blue-300 text-xs hidden sm:block">
                Bulk Email Verification &amp; Cleaning
              </p>
            </div>
          </div>

          {/* Company Badge */}
          <div className="text-right">
            <p className="text-gray-400 text-xs uppercase tracking-wider font-medium hidden sm:block">
              Powered by
            </p>
            <p className="text-blue-200 text-sm font-semibold">
              Mavrix Technologies
            </p>
          </div>
        </div>
      </div>
    </header>
  );
}
