import { useState } from 'react';

import { useText } from '../i18n/text';

interface Props {
  town: string;
  busy: boolean;
  error: string;
  onPhoto: (photo: File) => void;
  onTyped: (name: string) => void;
  onChangeTown: () => void;
  /** False with no signal: scans and searches wait for a connection. */
  online?: boolean;
  /** Shows the last saved results; missing when nothing is saved. */
  onShowSaved?: () => void;
}

interface PhotoInputProps {
  label: string;
  /** Opens the back camera straight away; otherwise the photo library. */
  camera?: boolean;
  busy: boolean;
  onPhoto: (photo: File) => void;
}

function PhotoInput({ label, camera, busy, onPhoto }: PhotoInputProps) {
  return (
    <input
      type="file"
      accept="image/*"
      capture={camera ? 'environment' : undefined}
      aria-label={label}
      disabled={busy}
      hidden
      onChange={(event) => {
        const file = event.target.files?.[0];
        if (file) onPhoto(file);
        event.target.value = '';
      }}
    />
  );
}

export function Scan({
  town,
  busy,
  error,
  onPhoto,
  onTyped,
  onChangeTown,
  online = true,
  onShowSaved,
}: Props) {
  const [typed, setTyped] = useState('');
  const t = useText();
  return (
    <section>
      <div className="town-bar">
        <span className="town-name">{town}</span>
        <button type="button" className="change-town" onClick={onChangeTown}>
          {t.change}
        </button>
      </div>
      {!online && (
        <div className="notice" role="status">
          <p>{t.offlineScan}</p>
          {onShowSaved && (
            <button type="button" className="button" onClick={onShowSaved}>
              {t.seeLastResults}
            </button>
          )}
        </div>
      )}
      <h1>{t.headline}</h1>
      <label className="button primary take-photo">
        {t.takePhoto}
        <PhotoInput label={t.takePhoto} camera busy={busy} onPhoto={onPhoto} />
      </label>
      <div className="choose-photo">
        <label className="change-town">
          {t.choosePhoto}
          <PhotoInput label={t.choosePhoto} busy={busy} onPhoto={onPhoto} />
        </label>
      </div>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          if (typed.trim()) onTyped(typed.trim());
        }}
      >
        <label htmlFor="typed">{t.orType}</label>
        <input
          id="typed"
          placeholder={t.typePlaceholder}
          value={typed}
          disabled={busy}
          onChange={(e) => setTyped(e.target.value)}
        />
        <button type="submit" disabled={busy}>
          {t.check}
        </button>
      </form>
      {busy && <p role="status">{t.sorting}</p>}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
