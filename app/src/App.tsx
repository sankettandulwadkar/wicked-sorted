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
import { loadTown, saveTown } from './lib/town';
import { Confirm } from './screens/Confirm';
import { Results } from './screens/Results';
import { Scan } from './screens/Scan';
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

  async function run<T>(request: () => Promise<T>, done: (value: T) => void) {
    setBusy(true);
    setError('');
    try {
      done(await request());
    } catch (caught) {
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
        setResult(sorted);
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
      setResult({ ...result, cards });
    } catch {
      // Keep the current card; the user can try again.
    }
  }

  function answer(index: number, condition: Condition) {
    if (!result) return;
    void resort(index, { name: result.cards[index].item, condition });
  }

  let screen;
  if (!town || picking) {
    screen = (
      <TownPicker
        onPick={(picked) => {
          saveTown(picked);
          setTown(picked);
          setPicking(false);
        }}
      />
    );
  } else if (result) {
    screen = (
      <Results
        result={result}
        onBack={() => setResult(null)}
        onAnswer={answer}
        onSuggest={(index, name) => void resort(index, { name })}
        onFeedback={(text, name, correct) => void sendMatchFeedback(text, name, correct)}
        here={here}
        onHere={setHere}
      />
    );
  } else if (found) {
    screen = (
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
    screen = (
      <Scan
        town={town}
        busy={busy}
        error={error}
        onChangeTown={() => setPicking(true)}
        onPhoto={(file) =>
          run(async () => (await identifyPhoto(await shrinkPhoto(file))).items, setFound)
        }
        onTyped={(name) => run(() => sortTyped(town, [name]), setResult)}
      />
    );
  }

  return (
    <>
      <header className="app-header">Wicked Sorted</header>
      <main>{screen}</main>
    </>
  );
}
