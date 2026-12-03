/**
 * StepBar — horizontal step indicator matching the design: numbered circles
 * connected by lines, completed steps show a check, active is blue, future is grey.
 */
import React from 'react';

const STEPS = [
  { id: 'input',      label: 'Upload' },
  { id: 'preview',    label: 'Preview' },
  { id: 'config',     label: 'Verify' },
  { id: 'processing', label: 'Verify' },
  { id: 'results',    label: 'Results' },
];

// Map workflow step id → step index (0-based)
const STEP_INDEX = {
  input:      0,
  preview:    1,
  config:     2,
  processing: 2,
  results:    3,
};

// Deduplicated display steps
const DISPLAY_STEPS = [
  { label: 'Upload',  index: 0 },
  { label: 'Preview', index: 1 },
  { label: 'Verify',  index: 2 },
  { label: 'Results', index: 3 },
];

export default function StepBar({ currentStep }) {
  const activeIndex = STEP_INDEX[currentStep] ?? 0;

  return (
    <div className="flex items-center justify-center gap-0 py-4">
      {DISPLAY_STEPS.map(({ label, index }, i) => {
        const done   = index < activeIndex;
        const active = index === activeIndex;

        return (
          <React.Fragment key={label}>
            {/* Step circle + label */}
            <div className="flex flex-col items-center gap-1">
              <div
                className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold border-2 transition-colors
                  ${done   ? 'bg-primary-600 border-primary-600 text-white'
                  : active ? 'bg-primary-600 border-primary-600 text-white'
                           : 'bg-white border-gray-300 text-gray-400'}`}
              >
                {done ? (
                  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={3} viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                ) : (
                  <span>{index + 1}</span>
                )}
              </div>
              <span className={`text-xs font-medium ${active ? 'text-primary-600' : done ? 'text-gray-600' : 'text-gray-400'}`}>
                {label}
              </span>
            </div>

            {/* Connector line (not after last) */}
            {i < DISPLAY_STEPS.length - 1 && (
              <div className={`w-16 sm:w-24 h-0.5 mb-4 mx-1 ${index < activeIndex ? 'bg-primary-600' : 'bg-gray-200'}`} />
            )}
          </React.Fragment>
        );
      })}
    </div>
  );
}
