import { useState } from 'react';

import { PickupReminders } from '../components/PickupReminders';
import { clearSaved, loadLast } from '../lib/saved';

interface Props {
  town: string;
  onChangeTown: () => void;
  onAbout: () => void;
  onBack: () => void;
}

export function Settings({ town, onChangeTown, onAbout, onBack }: Props) {
  const [hasSaved, setHasSaved] = useState(() => loadLast() !== null);
  return (
    <section className="settings">
      <button type="button" className="back" onClick={onBack}>
        ← Back
      </button>
      <h1>Settings</h1>

      <div className="setting">
        <p className="label">Town</p>
        <div className="town-bar">
          <span className="town-name">{town}</span>
          <button type="button" className="change-town" onClick={onChangeTown}>
            Change
          </button>
        </div>
      </div>

      <div className="setting">
        <p className="label">Pickup reminders</p>
        <PickupReminders town={town} />
      </div>

      <div className="setting">
        <p className="label">Saved on this phone</p>
        <p>
          Your town, pickup day and last results are saved on this phone only, so they
          still show when you have no signal.
        </p>
        {hasSaved ? (
          <button
            type="button"
            className="row-link danger"
            onClick={() => {
              clearSaved();
              setHasSaved(false);
            }}
          >
            Delete my saved results
          </button>
        ) : (
          <p className="hint">No saved results.</p>
        )}
      </div>

      <div className="setting">
        <p className="label">Our data</p>
        <button type="button" className="row-link" onClick={onAbout}>
          About our data
        </button>
        <a className="row-link" href="/privacy/">
          Privacy policy
        </a>
      </div>
    </section>
  );
}
