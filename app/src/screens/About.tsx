interface Props {
  onBack: () => void;
}

/** How fresh our rules are and where they come from (spec: About our data). */
export function About({ onBack }: Props) {
  return (
    <section className="about">
      <button type="button" className="back" onClick={onBack}>
        ← Back
      </button>
      <h1>About our data</h1>
      <p>
        Every answer comes from official rules: the Massachusetts Department of
        Environmental Protection (MassDEP) and your town&apos;s own recycling pages. Each
        result shows the date we last checked your town&apos;s rules, with a link to them.
      </p>
      <h2>How often we check</h2>
      <ul>
        <li>Pickup schedules: every weekend.</li>
        <li>
          Recycling rules, drop-off sites, town details, donation lists and hours: on the
          1st of each month.
        </li>
        <li>Items Massachusetts bans from the trash: every three months.</li>
        <li>Open now and closing times: live from Google when you look.</li>
      </ul>
      <p>
        If your town changes a rule in the middle of the month, we may show the old rule
        until the 1st. For anything urgent, check your town&apos;s website.
      </p>
      <h2>What we keep</h2>
      <ul>
        <li>
          Photos are used once to name the items, then dropped. We never store them.
        </li>
        <li>Your town and last results stay on your phone.</li>
        <li>Your location, if you share it, never leaves your phone.</li>
        <li>
          Your address, if you use it to find your pickup days, is sent once to your
          town&apos;s pickup schedule and never saved. Only your pickup days stay on your
          phone.
        </li>
        <li>
          A random ID made by the app counts your daily scans. We only keep a scrambled
          version of it, for a day.
        </li>
        <li>
          When you tell us how we read a word, we keep the word and the vote, never who
          voted.
        </li>
      </ul>
      <p>
        <a href="/privacy/">Read the full privacy policy</a>.
      </p>
      <p className="hint">Town borders © OpenStreetMap contributors.</p>
    </section>
  );
}
