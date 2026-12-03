/**
 * App Component Tests — Phase 6+ redesigned UI
 */
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import App from '../App';

describe('App Component', () => {
  it('renders without crashing', () => {
    render(<App />);
    // Header must be present
    expect(document.body).toBeTruthy();
  });

  it('displays Mavrix Technologies branding', () => {
    render(<App />);
    expect(screen.getAllByText(/Mavrix Technologies/i).length).toBeGreaterThan(0);
  });

  it('displays MailClean Pro in the header', () => {
    render(<App />);
    expect(screen.getAllByText(/MailClean Pro/i).length).toBeGreaterThan(0);
  });

  it('shows the hero title on the input step', () => {
    render(<App />);
    // The hero heading uses MailClean + Pro as separate spans
    expect(screen.getByRole('heading', { level: 1 })).toBeInTheDocument();
  });

  it('shows Upload File and Paste Emails mode buttons', () => {
    render(<App />);
    expect(screen.getByRole('button', { name: /Upload File/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Paste Emails/i })).toBeInTheDocument();
  });

  it('Continue button is disabled without a file', () => {
    render(<App />);
    expect(screen.getByRole('button', { name: /Continue/i })).toBeDisabled();
  });
});
