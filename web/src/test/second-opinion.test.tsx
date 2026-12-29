import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';

import { SecondOpinion } from '../features/reports/SecondOpinion';
import type { ProcessingRun } from '../lib/types';

const run = (status: ProcessingRun['status'], details = {}): ProcessingRun => ({
  stage: 'second_opinion', provider: 'sarvam_prism', model: 'sarvam-prism', status,
  duration_ms: 1, confidence: null, error: null, details, created_at: '2026-12-29T00:00:00Z',
});

it('shows Prism probabilities as advisory, and nothing when the check failed', () => {
  const { rerender } = render(<SecondOpinion runs={[run('succeeded', { probabilities: { life_at_risk: 0.934 } })]} />);
  expect(screen.getByText('93%')).toBeTruthy();
  expect(screen.getByText(/does not change the priority/)).toBeTruthy();
  rerender(<SecondOpinion runs={[run('failed')]} />);
  expect(screen.queryByLabelText('Second opinion')).toBeNull();
});
