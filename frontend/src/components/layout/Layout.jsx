/**
 * Layout — shell with sticky header, step bar, main content, footer.
 * Accepts headerRight prop to inject contextual header buttons (e.g. "Start Over").
 */
import React from 'react';
import Header from './Header.jsx';
import StepBar from './StepBar.jsx';

export default function Layout({ children, currentStep, headerRight }) {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <Header rightSlot={headerRight} />

      {/* Step indicator — only shown when a step is active */}
      {currentStep && currentStep !== 'input' && (
        <div className="bg-white border-b border-gray-200 shadow-sm">
          <div className="max-w-5xl mx-auto px-4">
            <StepBar currentStep={currentStep} />
          </div>
        </div>
      )}

      <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-8">
        {children}
      </main>

      <footer className="border-t border-gray-200 bg-white">
        <div className="max-w-5xl mx-auto px-4 py-3">
          <p className="text-center text-xs text-gray-400">
            MailClean Pro v0.1.0 &mdash; &copy; 2026 Mavrix Technologies.
            All data is processed temporarily and never stored.
          </p>
        </div>
      </footer>
    </div>
  );
}
