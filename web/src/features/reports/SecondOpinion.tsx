import { humanize } from '../../lib/format';
import type { ProcessingRun } from '../../lib/types';

const OPINION: Record<string, string> = {
  life_at_risk: 'Life in immediate danger', cannot_leave: 'People cannot leave', needs_medical: 'Urgent medical care needed',
};

/** Sarvam Prism's yes/no probabilities. Advisory: never used for priority. */
export function SecondOpinion({ runs }: { runs: ProcessingRun[] }) {
  const run = runs.filter((r) => r.stage === 'second_opinion' && r.status === 'succeeded').at(-1);
  const probabilities = run?.details.probabilities as Record<string, number> | undefined;
  if (!probabilities) return null;
  return (
    <section className="stack-sm" aria-label="Second opinion">
      <h3 className="section-title">Second opinion (Sarvam Prism)</h3>
      <ul className="stack-sm small" style={{ listStyle: 'none', margin: 0, padding: 0 }}>
        {Object.entries(probabilities).map(([key, p]) => (
          <li key={key}>{OPINION[key] ?? humanize(key)}: <strong className="num">{Math.round(p * 100)}%</strong> likely</li>
        ))}
      </ul>
      <p className="xs muted">A model's reading of the report. It does not change the priority.</p>
    </section>
  );
}
