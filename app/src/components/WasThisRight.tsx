import { useId, useState } from 'react';

import { countEvent, sendReport, type ReportReason } from '../api/client';
import { shownName, type Card } from '../api/types';
import { useText } from '../i18n/text';
import { loadTown } from '../lib/town';

const REASONS: ReportReason[] = ['wrong_bin', 'place_wrong', 'other'];

type Step = 'ask' | 'thanks' | 'report' | 'sent';

interface PlaceChoice {
  name: string;
  address: string;
  label: string;
}

/** The place a report is about: the one picked, or the only one shown. */
function reportedPlace(
  reason: ReportReason,
  places: PlaceChoice[],
  picked: number | null,
): { place: string; address: string } {
  const place = places.length === 1 ? places[0] : places[picked ?? -1];
  if (reason !== 'place_wrong' || !place) return { place: '', address: '' };
  return { place: place.name, address: place.address };
}

/** Up to 4 places to pick from; a street is added when names repeat. */
export function placeChoices(card: Card): PlaceChoice[] {
  const seen = new Set<string>();
  const unique = card.places.filter((p) => {
    const id = `${p.name}|${p.address}`;
    if (seen.has(id)) return false;
    seen.add(id);
    return true;
  });
  const choices = unique.slice(0, 4);
  return choices.map(({ name, address = '' }) => {
    const repeated = choices.filter((p) => p.name === name).length > 1;
    const street = address.split(',')[0];
    return { name, address, label: repeated && street ? `${name}, ${street}` : name };
  });
}

/** "Was this right?" with thumbs, and a short report form after a thumbs down. */
export function WasThisRight({ card }: { card: Card }) {
  const [step, setStep] = useState<Step>('ask');
  const [reason, setReason] = useState<ReportReason | null>(null);
  const [picked, setPicked] = useState<number | null>(null);
  const [note, setNote] = useState('');
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(false);
  const noteId = useId();
  const t = useText();
  const name = shownName(card, card.item);
  const places = placeChoices(card);

  function rate(up: boolean) {
    void countEvent(`${up ? 'thumbs_up' : 'thumbs_down'}#${card.verdict}`);
    setStep(up ? 'thanks' : 'report');
  }

  async function send() {
    if (!reason) return;
    setSending(true);
    setFailed(false);
    const ok = await sendReport({
      town: loadTown() ?? '',
      item: card.item,
      verdict: card.verdict,
      rule_ids: card.rule_ids,
      ...reportedPlace(reason, places, picked),
      reason,
      note: note.trim(),
    });
    setSending(false);
    if (ok) setStep('sent');
    else setFailed(true);
  }

  if (step === 'thanks') return <p className="hint was-right">{t.thanksForLetting}</p>;
  if (step === 'sent') return <p className="hint was-right">{t.reportSent}</p>;

  return (
    <div className="was-right">
      {step === 'ask' && (
        <div className="was-right-row">
          <span>{t.wasThisRight}</span>
          <button
            type="button"
            className="chip thumb"
            aria-label={t.wasRight(name)}
            onClick={() => rate(true)}
          >
            👍
          </button>
          <button
            type="button"
            className="chip thumb"
            aria-label={t.wasWrong(name)}
            onClick={() => rate(false)}
          >
            👎
          </button>
        </div>
      )}
      {step === 'report' && (
        <form
          className="report-form"
          onSubmit={(event) => {
            event.preventDefault();
            void send();
          }}
        >
          <p>{t.whatWasWrong}</p>
          <div className="chips" role="group" aria-label={t.whatWasWrong}>
            {REASONS.map((value) => (
              <button
                key={value}
                type="button"
                className="chip"
                aria-pressed={reason === value}
                onClick={() => setReason(value)}
              >
                {t.reasons[value]}
              </button>
            ))}
          </div>
          {reason === 'place_wrong' && places.length > 1 && (
            <div className="chips" role="group" aria-label={t.whichPlace}>
              {places.map((choice, index) => (
                <button
                  key={`${choice.name}-${choice.address}`}
                  type="button"
                  className="chip"
                  aria-pressed={picked === index}
                  onClick={() => setPicked(index)}
                >
                  {choice.label}
                </button>
              ))}
            </div>
          )}
          <label htmlFor={noteId}>{t.tellUsMore}</label>
          <textarea
            id={noteId}
            rows={2}
            maxLength={300}
            value={note}
            placeholder={t.notePlaceholder}
            onChange={(event) => setNote(event.target.value)}
          />
          <div className="report-buttons">
            <button
              type="submit"
              className="button primary"
              disabled={!reason || sending}
            >
              {sending ? t.sending : t.sendReport}
            </button>
            <button type="button" className="link" onClick={() => setStep('ask')}>
              {t.cancel}
            </button>
          </div>
          {failed && <p role="alert">{t.sendFailed}</p>}
        </form>
      )}
    </div>
  );
}
