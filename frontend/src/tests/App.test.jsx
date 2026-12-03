/**
 * App Component Tests — Phase 4 (Live API Integration)
 */

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import App from '../App';

describe('App Component — Phase 4', () => {
  it('renders without crashing', () => {
    render(<App />);
    expect(screen.getByRole('banner')).toBeInTheDocument();
  });

  it('displays Mavrix Technologies branding in header', () => {
    render(<App />);
    expect(screen.getAllByText(/Mavrix Technologies/i).length).toBeGreaterThan(0);
  });

  it('displays MailClean Pro title', () => {
    render(<App />);
    expect(screen.getByText('MailClean Pro')).toBeInTheDocument();
  });

  it('shows the main workflow page starting at input step', () => {
    render(<App />);
    expect(screen.getByText(/Upload or Paste Emails/i)).toBeInTheDocument();
  });

  it('shows file upload and paste tabs', () => {
    render(<App />);
    expect(screen.getByRole('button', { name: /Upload File/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^Paste Emails$/i })).toBeInTheDocument();
  });

  it('shows Continue to Preview button disabled without a file', () => {
    render(<App />);
    const btn = screen.getByRole('button', { name: /Continue to Preview/i });
    expect(btn).toBeDisabled();
  });
});
