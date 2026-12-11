import { countEvent, type Condition } from '../api/client';
import { shownName, type Card, type Place } from '../api/types';
import type { Strings } from '../i18n/strings';
import { useText } from '../i18n/text';
import { byDistance, formatMiles, type Here } from '../lib/distance';
import { MatchCheck } from './MatchCheck';
import { SellOption } from './SellOption';
import { WasThisRight } from './WasThisRight';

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
  const t = useText();
  const label = t.verdicts[card.verdict];
  const name = shownName(card, card.item);
  return (
    <article className={`card verdict-${card.verdict}`} aria-label={`${name}: ${label}`}>
      <p className="label">{label}</p>
      <h2>{name}</h2>
      <p>{card.reason}</p>
      <p className="next-step">{card.next_step}</p>
      {card.places.length > 0 && (
        <ul className="places">
          {byDistance(card.places, here ?? null)
            .slice(0, SHOWN_PLACES)
            .map(({ place, miles }) => (
              <li key={`${place.name}-${place.address}`}>
                <a
                  href={place.website}
                  target="_blank"
                  rel="noreferrer"
                  onClick={() => void countEvent('action#website')}
                >
                  {place.name}
                </a>
                {miles != null && (
                  <span className="distance"> · {formatMiles(miles)}</span>
                )}
                {place.address && <p className="address">{place.address}</p>}
                {place.reported_closed && (
                  <p className="reported-closed">{t.reportedClosed}</p>
                )}
                {place.open_status && (
                  <p className="open-status">
                    <strong>{place.open_status}</strong>
                  </p>
                )}
                {place.hours && <p className="hours">{place.hours}</p>}
                {place.note && <p className="place-note">{place.note}</p>}
                <PlaceActions place={place} />
              </li>
            ))}
        </ul>
      )}
      {card.places.length > SHOWN_PLACES && (
        <p className="hint">
          {here
            ? t.closestOf(SHOWN_PLACES, card.places.length)
            : t.placesTakeThis(card.places.length, t.useLocation)}
        </p>
      )}
      {card.safety_tip && <p className="tip">{t.safety(card.safety_tip)}</p>}
      <MatchCheck card={card} onPick={onSuggest} onFeedback={onFeedback} />
      {card.question && (
        <div className="question">
          <p>{card.question}</p>
          <div className="chips" role="group" aria-label={card.question}>
            <button type="button" className="chip" onClick={() => onAnswer('works')}>
              {t.yes}
            </button>
            <button type="button" className="chip" onClick={() => onAnswer('broken')}>
              {t.no}
            </button>
          </div>
        </div>
      )}
      {card.link && card.link !== townLink && (
        <p className="meta">
          <a href={card.link} target="_blank" rel="noreferrer">
            {t.findDropOffSite}
          </a>
        </p>
      )}
      <SellOption card={card} />
      <WasThisRight card={card} />
    </article>
  );
}

/** Pilot-total names for the next-step links a place can have. */
const ACTION_EVENTS: Record<string, string> = {
  'Find a bin': 'find_bin',
  'Find a drop-off': 'find_drop_off',
  'Book a pickup': 'book_pickup',
  'Email photos first': 'email_first',
  'See dates': 'see_dates',
};

interface Step {
  label: string;
  event: string;
  url: string;
  aria: string;
}

/** Directions when there's an address; otherwise the place's own next step, if any. */
function nextStep(place: Place, t: Strings): Step | null {
  if (place.directions_url) {
    return {
      label: t.directions,
      event: 'directions',
      url: place.directions_url,
      aria: t.directionsTo(place.name),
    };
  }
  if (!place.action_label || !place.action_url) return null;
  const label = t.actions[place.action_label] ?? place.action_label;
  return {
    label,
    event: ACTION_EVENTS[place.action_label] ?? 'website',
    url: place.action_url,
    aria: `${label}: ${place.name}`,
  };
}

/** One compact row of next steps: Directions (or Find a bin, Book a pickup) and Call. */
function PlaceActions({ place }: { place: Place }) {
  const t = useText();
  const step = nextStep(place, t);
  if (!step && !place.phone) return null;
  return (
    <p className="place-actions">
      {step && (
        <a
          href={step.url}
          target="_blank"
          rel="noreferrer"
          aria-label={step.aria}
          onClick={() => void countEvent(`action#${step.event}`)}
        >
          {step.label}
        </a>
      )}
      {place.phone && (
        <a
          href={`tel:${place.phone.replace(/[^\d+]/g, '')}`}
          aria-label={t.callPlace(place.name, place.phone)}
          onClick={() => void countEvent('action#call')}
        >
          {t.call}
        </a>
      )}
    </p>
  );
}
