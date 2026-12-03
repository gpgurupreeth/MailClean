/**
 * App Component Tests — Phase 2 UI Foundation
 */

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import App from '../App';

describe('App Component — Phase 2', () => {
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

  it('shows the main workflow page', () => {
    render(<App />);
    // Phase 2 shows "Upload or Paste Emails" as the first step
    expect(screen.getByText(/Upload or Paste Emails/i)).toBeInTheDocument();
  });

  it('displays Phase 2 mock data notice', () => {
    render(<App />);
    expect(screen.getByText(/Phase 2/i)).toBeInTheDocument();
    expect(screen.getByText(/mock data/i)).toBeInTheDocument();
  });

  it('shows file upload and paste tabs', () => {
    render(<App />);
    // Use role="button" to find the specific tab, not the heading text
    expect(screen.getByRole('button', { name: /Upload File/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^Paste Emails$/i })).toBeInTheDocument();
  });
});
