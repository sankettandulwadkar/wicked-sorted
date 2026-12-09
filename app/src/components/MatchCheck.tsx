import { useState } from 'react';

import { reportMissing } from '../api/client';
import type { Card } from '../api/types';

interface Props {
  card: Card;
  /** Sorts the card again under a name the user picked. */
  onPick: (name: string) => void;
  /** Teaches the matcher whether reading `text` as `name` was right. */
  onFeedback: (text: string, name: string, correct: boolean) => void;
}

function Choices({ card, onPick, onFeedback }: Props) {
  const [missing, setMissing] = useState(false);
  if (missing) {
    return (
      <p className="hint">
        Thanks! We don&apos;t have a rule for {card.item} yet, so we&apos;ve added it to
        our list. Until then, check your town&apos;s rules below.
      </p>
    );
  }
  if (card.suggestions.length === 0) {
    return <p className="hint">Try typing it a different way.</p>;
  }
  return (
    <div className="chips" role="group" aria-label="Did you mean">
      {/* The name we read comes first: it's right, we just have no rule yet. */}
      <button
        type="button"
        className="chip"
        onClick={() => {
          void reportMissing(card.item);
          setMissing(true);
        }}
      >
        {card.item}
      </button>
      {card.suggestions
        .filter((name) => name !== card.item)
        .map((name) => (
          <button
            key={name}
            type="button"
            className="chip"
            onClick={() => {
              onFeedback(card.item, name, true);
              onPick(name);
            }}
          >
            {name}
          </button>
        ))}
    </div>
  );
}

/**
 * Shows how a typed word was read ("We sorted hoodie as clothes. Is that right?") and lets the
 * user confirm or correct it. Every answer helps the matcher learn.
 */
export function MatchCheck(props: Props) {
  const { card, onFeedback } = props;
  const [answer, setAnswer] = useState<'yes' | 'no' | null>(null);

  if (!card.matched_as) {
    return card.suggestions.length > 0 ? <Choices {...props} /> : null;
  }
  return (
    <div className="match-check">
      <p>
        We sorted <strong>{card.item}</strong> as <strong>{card.matched_as}</strong>
        {card.match_learned && ', as people like you taught us'}. Is that right?
      </p>
      {answer === null && (
        <div className="chips" role="group" aria-label="Is that right?">
          <button
            type="button"
            className="chip"
            onClick={() => {
              onFeedback(card.item, card.matched_as, true);
              setAnswer('yes');
            }}
          >
            Yes
          </button>
          <button
            type="button"
            className="chip"
            onClick={() => {
              onFeedback(card.item, card.matched_as, false);
              setAnswer('no');
            }}
          >
            No
          </button>
        </div>
      )}
      {answer === 'yes' && <p className="hint">Thanks! That helps the app learn.</p>}
      {answer === 'no' && (
        <>
          {card.suggestions.length > 0 && <p className="hint">Which of these is it?</p>}
          <Choices {...props} />
        </>
      )}
    </div>
  );
}
