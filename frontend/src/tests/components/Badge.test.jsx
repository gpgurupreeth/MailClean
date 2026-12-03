/**
 * Badge Component Tests
 */

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import Badge from '../../components/ui/Badge.jsx';

describe('Badge Component', () => {
  it.each([
    ['valid',      'Valid'],
    ['invalid',    'Invalid'],
    ['duplicate',  'Duplicate'],
    ['disposable', 'Disposable'],
    ['unknown',    'Unknown'],
    ['risky',      'Risky'],
  ])('renders correct label for status "%s"', (status, label) => {
    render(<Badge status={status} />);
    expect(screen.getByText(label)).toBeInTheDocument();
  });

  it('handles undefined status gracefully', () => {
    render(<Badge />);
    expect(screen.getByText('Unknown')).toBeInTheDocument();
  });

  it('is case-insensitive for status values', () => {
    render(<Badge status="VALID" />);
    expect(screen.getByText('Valid')).toBeInTheDocument();
  });
});
