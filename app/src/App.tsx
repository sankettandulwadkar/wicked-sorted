import { useState } from 'react';

import { ApiError, sortItems, sortPhoto, sortTyped } from './api/client';
import type { Condition } from './api/client';
import type { SortResponse } from './api/types';
import { shrinkPhoto } from './lib/photo';
import { loadTown, saveTown } from './lib/town';
import { Results } from './screens/Results';
import { Scan } from './screens/Scan';
import { TownPicker } from './screens/TownPicker';

export function App() {
  const [town, setTown] = useState<string | null>(loadTown);
  const [picking, setPicking] = useState(false);
  const [result, setResult] = useState<SortResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function run(request: () => Promise<SortResponse>) {
    setBusy(true);
    setError('');
    try {
      setResult(await request());
    } catch (caught) {
      setError(
        caught instanceof ApiError ? caught.message : "We couldn't read that photo.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function answer(index: number, condition: Condition) {
    if (!town || !result) return;
    const item = result.cards[index].item;
    try {
      const updated = await sortItems(town, [{ name: item, condition }]);
      const cards = result.cards.map((card, i) =>
        i === index ? updated.cards[0] : card,
      );
      setResult({ ...result, cards });
    } catch {
      // Keep the current card; the user can try again.
    }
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
    screen = <Results result={result} onBack={() => setResult(null)} onAnswer={answer} />;
  } else {
    screen = (
      <Scan
        town={town}
        busy={busy}
        error={error}
        onChangeTown={() => setPicking(true)}
        onPhoto={(file) => run(async () => sortPhoto(town, await shrinkPhoto(file)))}
        onTyped={(name) => run(() => sortTyped(town, [name]))}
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
