import { useState } from 'react';

import { reportMissing } from '../api/client';
import { shownName, type Card } from '../api/types';
import { useText } from '../i18n/text';

interface Props {
  card: Card;
  /** Sorts the card again under a name the user picked. */
  onPick: (name: string) => void;
  /** Teaches the matcher whether reading `text` as `name` was right. */
  onFeedback: (text: string, name: string, correct: boolean) => void;
}

function Choices({ card, onPick, onFeedback }: Props) {
  const [missing, setMissing] = useState(false);
  const t = useText();
  if (missing) {
    return <p className="hint">{t.addedMissing(shownName(card, card.item))}</p>;
  }
  if (card.suggestions.length === 0) {
    return <p className="hint">{t.typeDifferently}</p>;
  }
  return (
    <div className="chips" role="group" aria-label={t.didYouMean}>
      {/* The name we read comes first: it's right, we just have no rule yet. */}
      <button
        type="button"
        className="chip"
        onClick={() => {
          void reportMissing(card.item);
          setMissing(true);
        }}
      >
        {shownName(card, card.item)}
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
            {shownName(card, name)}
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
  const t = useText();

  if (!card.matched_as) {
    return card.suggestions.length > 0 ? <Choices {...props} /> : null;
  }
  return (
    <div className="match-check">
      <p>
        {t.sortedAs[0]}
        <strong>{shownName(card, card.item)}</strong>
        {t.sortedAs[1]}
        <strong>{shownName(card, card.matched_as)}</strong>
        {card.match_learned && t.sortedAsLearned}
        {t.sortedAs[2]}
      </p>
      {answer === null && (
        <div className="chips" role="group" aria-label={t.isThatRight}>
          <button
            type="button"
            className="chip"
            onClick={() => {
              onFeedback(card.item, card.matched_as, true);
              setAnswer('yes');
            }}
          >
            {t.yes}
          </button>
          <button
            type="button"
            className="chip"
            onClick={() => {
              onFeedback(card.item, card.matched_as, false);
              setAnswer('no');
            }}
          >
            {t.no}
          </button>
        </div>
      )}
      {answer === 'yes' && <p className="hint">{t.thanksLearn}</p>}
      {answer === 'no' && (
        <>
          {card.suggestions.length > 0 && <p className="hint">{t.whichOfThese}</p>}
          <Choices {...props} />
        </>
      )}
    </div>
  );
}
