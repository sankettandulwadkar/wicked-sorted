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
  /** Shown above the cards, e.g. when these are saved results with no signal. */
  notice?: string;
  onBack: () => void;
  onAnswer: (index: number, condition: Condition) => void;
  onSuggest: (index: number, name: string) => void;
  onFeedback: (text: string, name: string, correct: boolean) => void;
  /** The phone's position for this visit, if shared. Never saved or sent anywhere. */
  here: Here | null;
  onHere: (here: Here) => void;
}

type LocateState = 'idle' | 'busy' | 'failed';

/** A small "Use location" button on the right of the top bar, like the town's Change. */
function NearMe({
  here,
  onHere,
  state,
  setState,
}: Pick<Props, 'here' | 'onHere'> & {
  state: LocateState;
  setState: (state: LocateState) => void;
}) {
  if (here) {
    return <span className="hint near-me">Closest first</span>;
  }
  return (
    <button
      type="button"
      className="change-town"
      disabled={state === 'busy'}
      onClick={() => {
        setState('busy');
        locate().then(onHere, () => setState('failed'));
      }}
    >
      {state === 'busy' ? 'Finding…' : state === 'failed' ? 'Try again' : 'Use location'}
    </button>
  );
}

function Notices({ result, notice }: Pick<Props, 'result' | 'notice'>) {
  return (
    <>
      {notice && (
        <p className="notice" role="status">
          {notice}
        </p>
      )}
      {!result.town_covered && (
        <p className="notice">
          Local details for your town aren&apos;t covered yet, so these are statewide
          answers.
        </p>
      )}
      {result.cards.length === 0 && (
        <p>We didn&apos;t find any items. Try another photo.</p>
      )}
    </>
  );
}

export function Results({
  result,
  notice,
  onBack,
  onAnswer,
  onSuggest,
  onFeedback,
  here,
  onHere,
}: Props) {
  const [locating, setLocating] = useState<LocateState>('idle');
  const mapped = result.cards.some((card) => card.places.some((p) => p.lat != null));
  return (
    <section>
      <h1 className="visually-hidden">
        {result.cards.length === 1
          ? 'Your result'
          : `Your ${result.cards.length} results`}
      </h1>
      <div className="town-bar">
        <button type="button" className="tile" onClick={onBack}>
          ← Scan again
        </button>
        {mapped && (
          <NearMe here={here} onHere={onHere} state={locating} setState={setLocating} />
        )}
      </div>
      {locating === 'failed' && !here && (
        <p className="hint">
          We couldn&apos;t get your location. Check location access for this site.
        </p>
      )}
      <Notices result={result} notice={notice} />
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
