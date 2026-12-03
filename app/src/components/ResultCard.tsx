import type { Condition } from '../api/client';
import type { Card } from '../api/types';
import { byDistance, formatMiles, type Here } from '../lib/distance';
import { VERDICT_LABELS } from '../lib/verdict';
import { MatchCheck } from './MatchCheck';

interface Props {
  card: Card;
  onAnswer: (condition: Condition) => void;
  onSuggest: (name: string) => void;
  onFeedback: (text: string, name: string, correct: boolean) => void;
  /** The town's rules page, shown once under all the cards, not on each one. */
  townLink?: string;
  /** The phone's position, if the person shared it; places are then sorted by distance. */
  here?: Here | null;
}

/** A town can have dozens of bins; the card shows the first few (closest, if shared). */
const SHOWN_PLACES = 3;

export function ResultCard({
  card,
  onAnswer,
  onSuggest,
  onFeedback,
  townLink,
  here,
}: Props) {
  const label = VERDICT_LABELS[card.verdict];
  return (
    <article
      className={`card verdict-${card.verdict}`}
      aria-label={`${card.item}: ${label}`}
    >
      <p className="label">{label}</p>
      <h2>{card.item}</h2>
      <p>{card.reason}</p>
      <p className="next-step">{card.next_step}</p>
      {card.places.length > 0 && (
        <ul className="places">
          {byDistance(card.places, here ?? null)
            .slice(0, SHOWN_PLACES)
            .map(({ place, miles }) => (
              <li key={`${place.name}-${place.address}`}>
                <a href={place.website} target="_blank" rel="noreferrer">
                  {place.name}
                </a>
                {miles != null && (
                  <span className="distance"> · {formatMiles(miles)}</span>
                )}
                {place.address && <p className="address">{place.address}</p>}
                {place.open_status && (
                  <p className="open-status">
                    <strong>{place.open_status}</strong>
                  </p>
                )}
                {place.hours && <p className="hours">{place.hours}</p>}
                {place.phone && (
                  <p>
                    <a href={`tel:${place.phone.replace(/[^\d+]/g, '')}`}>
                      {place.phone}
                    </a>
                  </p>
                )}
                {place.note && <p className="place-note">{place.note}</p>}
                {place.directions_url && (
                  <a
                    className="button"
                    href={place.directions_url}
                    target="_blank"
                    rel="noreferrer"
                    aria-label={`Directions to ${place.name}`}
                  >
                    Directions
                  </a>
                )}
              </li>
            ))}
        </ul>
      )}
      {card.places.length > SHOWN_PLACES && (
        <p className="hint">
          {here
            ? `The ${SHOWN_PLACES} closest of ${card.places.length} places.`
            : `${card.places.length} places take this. Tap "Show closest places first" to see the ones near you.`}
        </p>
      )}
      {card.safety_tip && <p className="tip">Safety: {card.safety_tip}</p>}
      <MatchCheck card={card} onPick={onSuggest} onFeedback={onFeedback} />
      {card.question && (
        <div className="question">
          <p>{card.question}</p>
          <button type="button" onClick={() => onAnswer('works')}>
            Yes
          </button>
          <button type="button" onClick={() => onAnswer('broken')}>
            No
          </button>
        </div>
      )}
      {card.link && card.link !== townLink && (
        <p className="meta">
          <a href={card.link} target="_blank" rel="noreferrer">
            Find a drop-off site
          </a>
        </p>
      )}
    </article>
  );
}
