import type { Condition } from '../api/client';
import type { SortResponse } from '../api/types';
import { ResultCard } from '../components/ResultCard';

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
        />
      ))}
      <button type="button" className="button primary wide" onClick={onBack}>
        Scan something else
      </button>
    </section>
  );
}
