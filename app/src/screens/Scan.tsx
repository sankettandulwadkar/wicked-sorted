import { useState } from 'react';

interface Props {
  town: string;
  busy: boolean;
  error: string;
  onPhoto: (photo: File) => void;
  onTyped: (name: string) => void;
  onChangeTown: () => void;
}

export function Scan({ town, busy, error, onPhoto, onTyped, onChangeTown }: Props) {
  const [typed, setTyped] = useState('');
  return (
    <section>
      <div className="town-bar">
        <span className="town-name">{town}</span>
        <button type="button" className="change-town" onClick={onChangeTown}>
          Change
        </button>
      </div>
      <h1>What are you getting rid of?</h1>
      <label className="button primary">
        Take or choose a photo
        <input
          type="file"
          accept="image/*"
          capture="environment"
          aria-label="Take or choose a photo"
          disabled={busy}
          hidden
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) onPhoto(file);
            event.target.value = '';
          }}
        />
      </label>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          if (typed.trim()) onTyped(typed.trim());
        }}
      >
        <label htmlFor="typed">Or type an item</label>
        <input
          id="typed"
          placeholder="e.g. jacket, TV, pizza box"
          value={typed}
          disabled={busy}
          onChange={(e) => setTyped(e.target.value)}
        />
        <button type="submit" disabled={busy}>
          Check
        </button>
      </form>
      {busy && <p role="status">Sorting…</p>}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
