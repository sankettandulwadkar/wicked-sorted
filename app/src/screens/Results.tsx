import type { Condition } from '../api/client';
import type { SortResponse } from '../api/types';
import { useState } from 'react';

import { ResultCard } from '../components/ResultCard';
import { locate, type Here } from '../lib/distance';

/** Turns "2026-12-03" into "Dec 3, 2026". */
export function formatDate(iso: string): string {
  const [year, month, day] = iso.split('-').map(Number);
  if (!year || !month || !day) return iso;
  return new Date(year, month - 1, day).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

interface Props {
  result: SortResponse;
  onBack: () => void;
  onAnswer: (index: number, condition: Condition) => void;
  onSuggest: (index: number, name: string) => void;
  onFeedback: (text: string, name: string, correct: boolean) => void;
  /** The phone's position for this visit, if shared. Never saved or sent anywhere. */
  here: Here | null;
  onHere: (here: Here) => void;
}

function NearMe({ here, onHere }: Pick<Props, 'here' | 'onHere'>) {
  const [state, setState] = useState<'idle' | 'busy' | 'failed'>('idle');
  if (here) {
    return <p className="hint">Places are sorted by distance from you.</p>;
  }
  return (
    <>
      <button
        type="button"
        className="button"
        disabled={state === 'busy'}
        onClick={() => {
          setState('busy');
          locate().then(onHere, () => setState('failed'));
        }}
      >
        {state === 'busy' ? 'Finding you…' : 'Show closest places first'}
      </button>
      <p className="hint">
        {state === 'failed'
          ? "We couldn't get your location. Check location access for this site."
          : 'Your location stays on your phone.'}
      </p>
    </>
  );
}

export function Results({
  result,
  onBack,
  onAnswer,
  onSuggest,
  onFeedback,
  here,
  onHere,
}: Props) {
  const mapped = result.cards.some((card) => card.places.some((p) => p.lat != null));
  return (
    <section>
      <button type="button" className="back" onClick={onBack}>
        ← Scan again
      </button>
      {!result.town_covered && (
        <p className="notice">
          Local details for your town aren&apos;t covered yet, so these are statewide
          answers.
        </p>
      )}
      {mapped && <NearMe here={here} onHere={onHere} />}
      {result.cards.length === 0 && (
        <p>We didn&apos;t find any items. Try another photo.</p>
      )}
      {result.cards.map((card, index) => (
        <ResultCard
          key={`${card.item}-${index}`}
          card={card}
          onAnswer={(condition) => onAnswer(index, condition)}
          onSuggest={(name) => onSuggest(index, name)}
          onFeedback={onFeedback}
          townLink={result.rules_link}
          here={here}
        />
      ))}
      {result.cards.length > 0 && result.rules_checked && (
        <p className="meta rules-source">
          Rules checked {formatDate(result.rules_checked)}
          {result.rules_link && (
            <>
              {' · '}
              <a href={result.rules_link} target="_blank" rel="noreferrer">
                {result.rules_town ? `${result.rules_town}’s rules` : 'Town rules'}
              </a>
            </>
          )}
        </p>
      )}
      <button type="button" className="button primary wide" onClick={onBack}>
        Scan something else
      </button>
    </section>
  );
}
