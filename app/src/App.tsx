import { useState } from 'react';

import {
  ApiError,
  identifyPhoto,
  sendMatchFeedback,
  sortItems,
  sortTyped,
} from './api/client';
import type { Condition, ItemIn } from './api/client';
import type { FoundItem, SortResponse } from './api/types';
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

export function App() {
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
    setOfflineNote(
      `You're offline. These are your last results, from ${savedLabel(saved)} (${saved.town}).`,
    );
    return true;
  }

  async function run<T>(request: () => Promise<T>, done: (value: T) => void) {
    setBusy(true);
    setError('');
    try {
      done(await request());
    } catch (caught) {
      if (caught instanceof ApiError && caught.offline && showSaved()) return;
      setError(
        caught instanceof ApiError ? caught.message : "We couldn't read that photo.",
      );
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

  return (
    <>
      <header className="app-header">
        Wicked Sorted
        {town && !page && (
          <button
            type="button"
            className="settings-button"
            aria-label="Settings"
            onClick={() => {
              setPage('settings');
              setPicking(false);
            }}
          >
            ⚙︎
          </button>
        )}
      </header>
      <main>{renderScreen()}</main>
    </>
  );
}
