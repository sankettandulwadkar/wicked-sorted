import type { Condition } from '../api/client';
import type { Card } from '../api/types';
import { VERDICT_LABELS } from '../lib/verdict';

interface Props {
  card: Card;
  onAnswer: (condition: Condition) => void;
  onSuggest: (name: string) => void;
}

export function ResultCard({ card, onAnswer, onSuggest }: Props) {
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
          {card.places.map((place) => (
            <li key={place.name}>
              <a href={place.website} target="_blank" rel="noreferrer">
                {place.name}
              </a>
              {place.address && <p className="address">{place.address}</p>}
              {place.open_status && (
                <p className="open-status">
                  <strong>{place.open_status}</strong>
                </p>
              )}
              {place.hours && <p className="hours">{place.hours}</p>}
              {place.phone && (
                <p>
                  <a href={`tel:${place.phone.replace(/[^\d+]/g, '')}`}>{place.phone}</a>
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
      {card.safety_tip && <p className="tip">Safety: {card.safety_tip}</p>}
      {card.suggestions.length > 0 && (
        <div className="chips" role="group" aria-label="Did you mean">
          {card.suggestions.map((name) => (
            <button
              key={name}
              type="button"
              className="chip"
              onClick={() => onSuggest(name)}
            >
              {name}
            </button>
          ))}
        </div>
      )}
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
      <p className="meta">
        {card.last_updated && <span>Updated {card.last_updated}</span>}
        {card.link && (
          <a href={card.link} target="_blank" rel="noreferrer">
            Town info
          </a>
        )}
      </p>
    </article>
  );
}
