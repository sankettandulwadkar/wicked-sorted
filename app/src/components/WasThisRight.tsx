import { useId, useState } from 'react';

import { countEvent, sendReport, type ReportReason } from '../api/client';
import { shownName, type Card } from '../api/types';
import { useText } from '../i18n/text';
import { loadTown } from '../lib/town';

const REASONS: ReportReason[] = ['wrong_bin', 'place_wrong', 'other'];

type Step = 'ask' | 'thanks' | 'report' | 'sent';

/**
 * Small thumbs in the corner of each card (the line under the results says what
 * they're for), and a short report form after a thumbs down.
 */
export function WasThisRight({ card }: { card: Card }) {
  const [step, setStep] = useState<Step>('ask');
  const [reason, setReason] = useState<ReportReason | null>(null);
  const [place, setPlace] = useState('');
  const [note, setNote] = useState('');
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(false);
  const noteId = useId();
  const t = useText();
  const name = shownName(card, card.item);
  const placeNames = [...new Set(card.places.map((p) => p.name))].slice(0, 3);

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
      place: reason === 'place_wrong' ? place : '',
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
          <button
            type="button"
            className="chip thumb"
            aria-label={t.wasRight(name)}
            title={t.wasRight(name)}
            onClick={() => rate(true)}
          >
            👍
          </button>
          <button
            type="button"
            className="chip thumb"
            aria-label={t.wasWrong(name)}
            title={t.wasWrong(name)}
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
          {reason === 'place_wrong' && placeNames.length > 1 && (
            <div className="chips" role="group" aria-label={t.whichPlace}>
              {placeNames.map((name) => (
                <button
                  key={name}
                  type="button"
                  className="chip"
                  aria-pressed={place === name}
                  onClick={() => setPlace(name)}
                >
                  {name}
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
