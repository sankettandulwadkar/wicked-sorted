import { useState } from 'react';

import { useText } from '../i18n/text';
import { locate } from '../lib/distance';
import { PILOT_TOWNS } from '../lib/town';
import { townAt } from '../lib/townFromPlace';

interface Props {
  onPick: (town: string) => void;
}

/** A color for each pilot town's card; its one useful line is in the strings. */
const TOWN_COLORS: Record<string, string> = {
  Boston: '#1d5fa8',
  Cambridge: '#a3312a',
  Milton: '#2e7d4f',
  Somerville: '#d9822b',
  Weston: '#6b4c9a',
};

export function TownPicker({ onPick }: Props) {
  const [other, setOther] = useState('');
  const [finding, setFinding] = useState(false);
  const [problem, setProblem] = useState('');
  const t = useText();

  async function useLocation() {
    setFinding(true);
    setProblem('');
    try {
      const town = townAt(await locate());
      if (town) {
        onPick(town);
        return;
      }
      setProblem(t.outsidePilot);
    } catch {
      setProblem(t.noLocationPick);
    } finally {
      setFinding(false);
    }
  }

  return (
    <section className="town-picker">
      <h1>{t.pickTown}</h1>
      <p>{t.townIntro}</p>
      <button
        type="button"
        className="change-town"
        onClick={useLocation}
        disabled={finding}
      >
        {finding ? t.findingTown : t.useMyLocation}
      </button>
      <p className="hint">{t.locationStays}</p>
      {problem && <p role="alert">{problem}</p>}
      <div className="town-list">
        {PILOT_TOWNS.map((town) => (
          <button
            key={town}
            type="button"
            className="town-card"
            aria-label={town}
            style={{ borderLeftColor: TOWN_COLORS[town] }}
            onClick={() => onPick(town)}
          >
            <span className="town-card-name">{town}</span>
            {t.townLines[town] && (
              <span className="town-card-line">{t.townLines[town]}</span>
            )}
          </button>
        ))}
      </div>
      <form
        className="other-town"
        onSubmit={(event) => {
          event.preventDefault();
          if (other.trim()) onPick(other.trim());
        }}
      >
        <label htmlFor="other-town">{t.anotherTown}</label>
        <div className="add-row">
          <input
            id="other-town"
            placeholder={t.townPlaceholder}
            value={other}
            onChange={(e) => setOther(e.target.value)}
          />
          <button type="submit">{t.use}</button>
        </div>
      </form>
    </section>
  );
}
