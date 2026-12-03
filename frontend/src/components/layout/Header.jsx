/**
 * Header — dark navy bar: Mavrix logo | MailClean Pro | right-side slot
 */
import React from 'react';

export default function Header({ rightSlot }) {
  return (
    <header className="bg-navy-900 shadow-lg sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-14">
          {/* Left — brand */}
          <div className="flex items-center gap-3">
            {/* Square "M" logo */}
            <div className="w-8 h-8 bg-primary-600 rounded-md flex items-center justify-center flex-shrink-0">
              <span className="text-white font-black text-sm leading-none">M</span>
            </div>
            {/* Divider + product name */}
            <div className="flex items-center gap-2.5">
              <span className="text-gray-400 text-sm font-medium">Mavrix Technologies</span>
              <span className="text-gray-600 text-sm">|</span>
              <span className="text-white font-semibold text-sm">MailClean Pro</span>
            </div>
          </div>

          {/* Centre — tagline (hidden on small screens) */}
          <span className="hidden md:block text-gray-400 text-xs tracking-wide">
            Bulk Email Verification &amp; Cleaning Tool
          </span>

          {/* Right — contextual action slot (e.g. "Start Over" button) */}
          <div className="flex items-center">
            {rightSlot ?? null}
          </div>
        </div>
      </div>
    </header>
  );
}
