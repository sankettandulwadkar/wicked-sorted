import type { Condition } from '../api/client';
import type { SortResponse } from '../api/types';
import { ResultCard } from '../components/ResultCard';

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
}

export function Results({ result, onBack, onAnswer, onSuggest, onFeedback }: Props) {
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
