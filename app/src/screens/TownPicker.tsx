import { useState } from 'react';

import { locate } from '../lib/distance';
import { PILOT_TOWNS } from '../lib/town';
import { townAt } from '../lib/townFromPlace';

interface Props {
  onPick: (town: string) => void;
}

/** One useful line and a color for each pilot town's card. */
const TOWN_CARDS: Record<string, { line: string; color: string }> = {
  Boston: { line: 'Weekly curbside · Zero Waste Days', color: '#1d5fa8' },
  Cambridge: { line: 'Weekly curbside · compost carts', color: '#a3312a' },
  Milton: { line: 'Weekly curbside, same day as trash', color: '#2e7d4f' },
  Somerville: { line: 'Weekly curbside · Zero-Sort', color: '#d9822b' },
  Weston: { line: 'Transfer Station · no curbside', color: '#6b4c9a' },
};

export function TownPicker({ onPick }: Props) {
  const [other, setOther] = useState('');
  const [finding, setFinding] = useState(false);
  const [problem, setProblem] = useState('');

  async function useLocation() {
    setFinding(true);
    setProblem('');
    try {
      const town = townAt(await locate());
      if (town) {
        onPick(town);
        return;
      }
      setProblem('You’re outside our pilot towns. Type your town below.');
    } catch {
      setProblem('We couldn’t get your location. Pick your town instead.');
    } finally {
      setFinding(false);
    }
  }

  return (
    <section className="town-picker">
      <h1>Pick your town</h1>
      <p>We use your town&apos;s rules. It&apos;s saved on this phone only.</p>
      <button
        type="button"
        className="change-town"
        onClick={useLocation}
        disabled={finding}
      >
        {finding ? 'Finding your town…' : 'Use my location'}
      </button>
      <p className="hint">Your location is checked on this phone and never sent.</p>
      {problem && <p role="alert">{problem}</p>}
      <div className="town-list">
        {PILOT_TOWNS.map((town) => (
          <button
            key={town}
            type="button"
            className="town-card"
            aria-label={town}
            style={{ borderLeftColor: TOWN_CARDS[town]?.color }}
            onClick={() => onPick(town)}
          >
            <span className="town-card-name">{town}</span>
            {TOWN_CARDS[town] && (
              <span className="town-card-line">{TOWN_CARDS[town].line}</span>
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
        <label htmlFor="other-town">Another Massachusetts town</label>
        <div className="add-row">
          <input
            id="other-town"
            placeholder="e.g. Arlington"
            value={other}
            onChange={(e) => setOther(e.target.value)}
          />
          <button type="submit">Use</button>
        </div>
      </form>
    </section>
  );
}
