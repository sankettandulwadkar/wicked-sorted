import { useLanguage, useText } from '../i18n/text';

interface Props {
  onBack: () => void;
}

/** How fresh our rules are and where they come from (spec: About our data). */
export function About({ onBack }: Props) {
  const t = useText();
  const { language } = useLanguage();
  return (
    <section className="about">
      <button type="button" className="back" onClick={onBack}>
        {t.back}
      </button>
      <h1>{t.aboutData}</h1>
      <p>{t.about.sources}</p>
      <h2>{t.about.howOften}</h2>
      <ul>
        {t.about.checks.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      <p>{t.about.midMonth}</p>
      <h2>{t.about.whatWeKeep}</h2>
      <ul>
        {t.about.keep.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      {language !== 'en' && <p>{t.about.translated}</p>}
      <p>
        <a href="/privacy/">{t.about.readPrivacy}</a>.
      </p>
      <p className="hint">{t.about.osm}</p>
    </section>
  );
}
