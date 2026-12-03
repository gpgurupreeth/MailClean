/**
 * App Component Tests
 */

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import App from '../App';

describe('App Component', () => {
  it('renders without crashing', () => {
    render(<App />);
    expect(screen.getByRole('banner')).toBeInTheDocument();
  });

  it('displays Mavrix Technologies branding', () => {
    render(<App />);
    expect(screen.getAllByText(/Mavrix Technologies/i).length).toBeGreaterThan(0);
  });

  it('shows application running status', () => {
    render(<App />);
    expect(screen.getByText(/Application Running Successfully/i)).toBeInTheDocument();
  });

  it('displays frontend and backend technology information', () => {
    render(<App />);
    expect(screen.getByText(/React \+ Vite \+ Tailwind CSS/i)).toBeInTheDocument();
    expect(screen.getByText(/Python \+ FastAPI/i)).toBeInTheDocument();
  });

  it('displays Phase 1 status', () => {
    render(<App />);
    expect(screen.getByText(/Phase 1/i)).toBeInTheDocument();
  });

  it('provides link to API documentation', () => {
    render(<App />);
    const apiLink = screen.getByText(/View API Documentation/i).closest('a');
    expect(apiLink).toHaveAttribute('href', 'http://localhost:8000/api/docs');
  });
});
