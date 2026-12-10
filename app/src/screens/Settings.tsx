import { useState } from 'react';

import { PickupReminders } from '../components/PickupReminders';
import {
  LANGUAGES,
  loadLanguageChoice,
  phoneLanguage,
  type Language,
} from '../i18n/language';
import { useLanguage, useText } from '../i18n/text';
import { clearSaved, loadLast } from '../lib/saved';

interface Props {
  town: string;
  onChangeTown: () => void;
  onAbout: () => void;
  onBack: () => void;
}

/** "Same as my phone", then each language in its own name. */
function LanguageChoice() {
  const t = useText();
  const { choose } = useLanguage();
  const [picked, setPicked] = useState<Language | null>(loadLanguageChoice);
  const options: [Language | null, string][] = [
    [null, t.sameAsPhone(LANGUAGES[phoneLanguage()])],
    ...(Object.entries(LANGUAGES) as [Language, string][]),
  ];
  return (
    <div className="chips" role="group" aria-label={t.language}>
      {options.map(([value, name]) => (
        <button
          key={value ?? 'phone'}
          type="button"
          className="chip"
          lang={value ?? undefined}
          aria-pressed={picked === value}
          onClick={() => {
            setPicked(value);
            choose(value);
          }}
        >
          {name}
        </button>
      ))}
    </div>
  );
}

export function Settings({ town, onChangeTown, onAbout, onBack }: Props) {
  const [hasSaved, setHasSaved] = useState(() => loadLast() !== null);
  const t = useText();
  return (
    <section className="settings">
      <button type="button" className="back" onClick={onBack}>
        {t.back}
      </button>
      <h1>{t.settings}</h1>

      <div className="setting">
        <p className="label">{t.town}</p>
        <div className="town-bar">
          <span className="town-name">{town}</span>
          <button type="button" className="change-town" onClick={onChangeTown}>
            {t.change}
          </button>
        </div>
      </div>

      <div className="setting">
        <p className="label">{t.language}</p>
        <LanguageChoice />
      </div>

      <div className="setting">
        <p className="label">{t.pickupReminders}</p>
        <PickupReminders town={town} />
      </div>

      <div className="setting">
        <p className="label">{t.savedOnPhone}</p>
        <p>{t.savedExplainer}</p>
        {hasSaved ? (
          <button
            type="button"
            className="row-link danger"
            onClick={() => {
              clearSaved();
              setHasSaved(false);
            }}
          >
            {t.deleteSaved}
          </button>
        ) : (
          <p className="hint">{t.noSaved}</p>
        )}
      </div>

      <div className="setting">
        <p className="label">{t.ourData}</p>
        <button type="button" className="row-link" onClick={onAbout}>
          {t.aboutData}
        </button>
        <a className="row-link" href="/privacy/">
          {t.privacyPolicy}
        </a>
      </div>
    </section>
  );
}
