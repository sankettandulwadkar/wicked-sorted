import { useId, useState } from 'react';

import { countEvent, sendReport, type ReportReason } from '../api/client';
import type { Card } from '../api/types';
import { loadTown } from '../lib/town';

const REASONS: [ReportReason, string][] = [
  ['wrong_bin', 'Wrong place to put it'],
  ['place_wrong', 'A place is closed or wrong'],
  ['other', 'Something else'],
];

type Step = 'ask' | 'thanks' | 'report' | 'sent';

/** "Was this right?" with thumbs, and a short report form after a thumbs down. */
export function WasThisRight({ card }: { card: Card }) {
  const [step, setStep] = useState<Step>('ask');
  const [reason, setReason] = useState<ReportReason | null>(null);
  const [place, setPlace] = useState('');
  const [note, setNote] = useState('');
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(false);
  const noteId = useId();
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

  if (step === 'thanks')
    return <p className="hint was-right">Thanks for letting us know!</p>;
  if (step === 'sent')
    return <p className="hint was-right">Thanks! We&apos;ll check it and fix it.</p>;

  return (
    <div className="was-right">
      {step === 'ask' && (
        <div className="was-right-row">
          <span>Was this right?</span>
          <button
            type="button"
            className="chip thumb"
            aria-label={`Yes, ${card.item} was right`}
            onClick={() => rate(true)}
          >
            👍
          </button>
          <button
            type="button"
            className="chip thumb"
            aria-label={`No, ${card.item} was wrong`}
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
          <p>What was wrong?</p>
          <div className="chips" role="group" aria-label="What was wrong?">
            {REASONS.map(([value, label]) => (
              <button
                key={value}
                type="button"
                className="chip"
                aria-pressed={reason === value}
                onClick={() => setReason(value)}
              >
                {label}
              </button>
            ))}
          </div>
          {reason === 'place_wrong' && placeNames.length > 1 && (
            <div className="chips" role="group" aria-label="Which place?">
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
          <label htmlFor={noteId}>Tell us more (optional)</label>
          <textarea
            id={noteId}
            rows={2}
            maxLength={300}
            value={note}
            placeholder="Please leave out names, phone numbers and addresses."
            onChange={(event) => setNote(event.target.value)}
          />
          <div className="report-buttons">
            <button
              type="submit"
              className="button primary"
              disabled={!reason || sending}
            >
              {sending ? 'Sending…' : 'Send report'}
            </button>
            <button type="button" className="link" onClick={() => setStep('ask')}>
              Cancel
            </button>
          </div>
          {failed && <p role="alert">We couldn&apos;t send it. Please try again.</p>}
        </form>
      )}
    </div>
  );
}
