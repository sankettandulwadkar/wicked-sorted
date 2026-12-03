import { useState } from 'react';

import { PILOT_TOWNS } from '../lib/town';

interface Props {
  onPick: (town: string) => void;
}

export function TownPicker({ onPick }: Props) {
  const [other, setOther] = useState('');
  return (
    <section>
      <h1>Pick your town</h1>
      <p>We use your town&apos;s rules. It&apos;s saved on this phone only.</p>
      <div className="town-list">
        {PILOT_TOWNS.map((town) => (
          <button key={town} type="button" onClick={() => onPick(town)}>
            {town}
          </button>
        ))}
      </div>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          if (other.trim()) onPick(other.trim());
        }}
      >
        <label htmlFor="other-town">Another Massachusetts town</label>
        <input id="other-town" value={other} onChange={(e) => setOther(e.target.value)} />
        <button type="submit">Use this town</button>
      </form>
    </section>
  );
}
