/**
 * MailClean Pro — Application Entry Point
 *
 * Phase 8: wraps app in ErrorBoundary, registers global error listeners.
 */

import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';
import ErrorBoundary from './components/ui/ErrorBoundary.jsx';
import './styles/index.css';

// Global unhandled promise rejection logger
// In production this would forward to a monitoring service (e.g. Sentry)
window.addEventListener('unhandledrejection', (event) => {
  console.error('[MailClean] Unhandled promise rejection:', event.reason);
  // Prevent the default "uncaught" console noise — we've already logged it
  event.preventDefault();
});

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </StrictMode>,
);
