import { useEffect, useRef, useState } from 'react';

import {
  ApiError,
  identifyPhoto,
  sendMatchFeedback,
  sortItems,
  sortTyped,
} from './api/client';
import type { Condition, ItemIn } from './api/client';
import type { FoundItem, SortResponse } from './api/types';
import { currentLanguage, saveLanguageChoice, type Language } from './i18n/language';
import { LanguageProvider } from './i18n/text';
import { STRINGS } from './i18n/strings';
import type { Here } from './lib/distance';
import { shrinkPhoto } from './lib/photo';
import { loadLast, saveLast, savedLabel } from './lib/saved';
import { useOnline } from './lib/useOnline';
import { loadTown, saveTown } from './lib/town';
import { About } from './screens/About';
import { Confirm } from './screens/Confirm';
import { Results } from './screens/Results';
import { Scan } from './screens/Scan';
import { Settings } from './screens/Settings';
import { TownPicker } from './screens/TownPicker';

/** Settings gear (Material Icons "settings", Apache 2.0), sized to the title. */
function GearIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      width="28"
      height="28"
      fill="currentColor"
      aria-hidden="true"
    >
      <path d="M19.14 12.94c.04-.3.06-.61.06-.94 0-.32-.02-.64-.07-.94l2.03-1.58a.49.49 0 0 0 .12-.61l-1.92-3.32a.488.488 0 0 0-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94l-.36-2.54a.484.484 0 0 0-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96c-.22-.08-.47 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.05.3-.09.63-.09.94s.02.64.07.94l-2.03 1.58a.49.49 0 0 0-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61l-2.01-1.58zM12 15.6c-1.98 0-3.6-1.62-3.6-3.6s1.62-3.6 3.6-3.6 3.6 1.62 3.6 3.6-1.62 3.6-3.6 3.6z" />
    </svg>
  );
}

export function App() {
  const [language, setLanguage] = useState<Language>(currentLanguage);
  const t = STRINGS[language];
  const [town, setTown] = useState<string | null>(loadTown);
  const [picking, setPicking] = useState(false);
  const [found, setFound] = useState<FoundItem[] | null>(null);
  const [result, setResult] = useState<SortResponse | null>(null);
  // Kept in memory for this visit only, never saved (spec: location is not stored).
  const [here, setHere] = useState<Here | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [page, setPage] = useState<'settings' | 'about' | null>(null);
  // Set when the results on screen are the saved ones, shown because there's no signal.
  const [offlineNote, setOfflineNote] = useState('');
  const online = useOnline();
  // Each new screen starts at the top, not where the last one was scrolled to.
  const screenName =
    page ?? (picking || !town ? 'town' : result ? 'results' : found ? 'confirm' : 'home');
  const firstScreen = useRef(true);
  useEffect(() => {
    window.scrollTo(0, 0);
    // Screen readers hear the new screen's title; skipped on first load so the
    // page opens normally.
    if (firstScreen.current) {
      firstScreen.current = false;
      return;
    }
    const title = document.querySelector<HTMLElement>('main h1');
    if (title) {
      title.tabIndex = -1;
      title.focus({ preventScroll: true });
    }
  }, [screenName]);

  function showResult(sorted: SortResponse) {
    setResult(sorted);
    setOfflineNote('');
    if (town) saveLast(town, sorted);
  }

  /** Shows the last saved results, if any, with a note that they're from before. */
  function showSaved(): boolean {
    const saved = loadLast();
    if (!saved) return false;
    setResult(saved.result);
    setOfflineNote(t.offlineSaved(savedLabel(saved), saved.town));
    return true;
  }

  async function run<T>(request: () => Promise<T>, done: (value: T) => void) {
    setBusy(true);
    setError('');
    try {
      done(await request());
    } catch (caught) {
      if (caught instanceof ApiError && caught.offline && showSaved()) return;
      setError(caught instanceof ApiError ? caught.message : t.photoUnreadable);
    } finally {
      setBusy(false);
    }
  }

  function sortConfirmed(items: ItemIn[]) {
    if (!town) return;
    void run(
      () => sortItems(town, items),
      (sorted) => {
        showResult(sorted);
        setFound(null);
      },
    );
  }

  async function resort(index: number, item: ItemIn) {
    if (!town || !result) return;
    try {
      const updated = await sortItems(town, [item]);
      const cards = result.cards.map((card, i) =>
        i === index ? updated.cards[0] : card,
      );
      showResult({ ...result, cards });
    } catch {
      // Keep the current card; the user can try again.
    }
  }

  function answer(index: number, condition: Condition) {
    if (!result) return;
    void resort(index, { name: result.cards[index].item, condition });
  }

  /** Settings and About our data, opened from the gear in the header. */
  function renderPage(current: string) {
    if (page === 'about') {
      return <About onBack={() => setPage('settings')} />;
    }
    return (
      <Settings
        town={current}
        onChangeTown={() => setPicking(true)}
        onAbout={() => setPage('about')}
        onBack={() => setPage(null)}
      />
    );
  }

  function renderScreen() {
    if (town && page && !picking) {
      return renderPage(town);
    } else if (!town || picking) {
      return (
        <TownPicker
          onPick={(picked) => {
            saveTown(picked);
            setTown(picked);
            setPicking(false);
          }}
        />
      );
    } else if (result) {
      return (
        <Results
          result={result}
          notice={offlineNote}
          onBack={() => {
            setResult(null);
            setOfflineNote('');
          }}
          onAnswer={answer}
          onSuggest={(index, name) => void resort(index, { name })}
          onFeedback={(text, name, correct) =>
            void sendMatchFeedback(text, name, correct)
          }
          here={here}
          onHere={setHere}
        />
      );
    } else if (found) {
      return (
        <Confirm
          found={found}
          busy={busy}
          error={error}
          onSort={sortConfirmed}
          onBack={() => {
            setFound(null);
            setError('');
          }}
        />
      );
    } else {
      return (
        <Scan
          town={town}
          busy={busy}
          error={error}
          onChangeTown={() => setPicking(true)}
          onPhoto={(file) =>
            run(
              async () => (await identifyPhoto(await shrinkPhoto(file))).items,
              setFound,
            )
          }
          onTyped={(name) => run(() => sortTyped(town, [name]), showResult)}
          online={online}
          onShowSaved={loadLast() ? () => void showSaved() : undefined}
        />
      );
    }
  }

  function chooseLanguage(choice: Language | null) {
    saveLanguageChoice(choice);
    setLanguage(currentLanguage());
  }

  return (
    <LanguageProvider language={language} choose={chooseLanguage}>
      <header className="app-header">
        Wicked Sorted
        {town && !page && (
          <button
            type="button"
            className="settings-button"
            aria-label={t.settings}
            onClick={() => {
              setPage('settings');
              setPicking(false);
            }}
          >
            <GearIcon />
          </button>
        )}
      </header>
      <main>{renderScreen()}</main>
    </LanguageProvider>
  );
}
