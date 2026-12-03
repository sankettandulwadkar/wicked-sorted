import { useState } from 'react';

import type { Condition, ItemIn } from '../api/client';
import type { FoundItem } from '../api/types';

interface Row {
  key: number;
  name: string;
  condition?: Condition;
  clean?: boolean;
  foodPackaging: boolean;
}

interface Props {
  found: FoundItem[];
  busy: boolean;
  error: string;
  onSort: (items: ItemIn[]) => void;
  onBack: () => void;
}

const CONDITIONS: { value: Condition; label: string }[] = [
  { value: 'works', label: 'Works' },
  { value: 'worn', label: 'Worn' },
  { value: 'broken', label: 'Broken' },
];

function toRows(found: FoundItem[]): Row[] {
  return found.map((item, key) => ({
    key,
    name: item.name,
    condition: item.condition ?? undefined,
    foodPackaging: item.food_packaging,
  }));
}

function Chip(props: { label: string; pressed: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      className="chip"
      aria-pressed={props.pressed}
      onClick={props.onClick}
    >
      {props.label}
    </button>
  );
}

export function Confirm({ found, busy, error, onSort, onBack }: Props) {
  const [rows, setRows] = useState<Row[]>(() => toRows(found));
  const [nextKey, setNextKey] = useState(found.length);
  const [added, setAdded] = useState('');

  function update(key: number, change: Partial<Row>) {
    setRows((current) => current.map((r) => (r.key === key ? { ...r, ...change } : r)));
  }

  function add() {
    const name = added.trim();
    if (!name) return;
    setRows((current) => [...current, { key: nextKey, name, foodPackaging: false }]);
    setNextKey(nextKey + 1);
    setAdded('');
  }

  const items: ItemIn[] = rows
    .filter((r) => r.name.trim())
    .map((r) => ({ name: r.name.trim(), condition: r.condition, clean: r.clean }));

  return (
    <section>
      <button type="button" className="link" onClick={onBack}>
        ← Retake photo
      </button>
      <h1>Is this everything?</h1>
      <p className="hint">Fix a name, remove extras, or tap how each item is.</p>
      {rows.length === 0 && <p>We didn&apos;t find any items. Add one below.</p>}
      <ul className="confirm-list">
        {rows.map((row, index) => (
          <li key={row.key}>
            <div className="confirm-row">
              <input
                aria-label={`Item ${index + 1} name`}
                value={row.name}
                maxLength={120}
                onChange={(e) => update(row.key, { name: e.target.value })}
              />
              <button
                type="button"
                className="link"
                aria-label={`Remove ${row.name}`}
                onClick={() => setRows(rows.filter((r) => r.key !== row.key))}
              >
                Remove
              </button>
            </div>
            <div className="chips" role="group" aria-label={`Condition of ${row.name}`}>
              {CONDITIONS.map((c) => (
                <Chip
                  key={c.value}
                  label={c.label}
                  pressed={row.condition === c.value}
                  onClick={() =>
                    update(row.key, {
                      condition: row.condition === c.value ? undefined : c.value,
                    })
                  }
                />
              ))}
            </div>
            {row.foodPackaging && (
              <div className="chips" role="group" aria-label={`Is ${row.name} clean?`}>
                <Chip
                  label="Clean"
                  pressed={row.clean === true}
                  onClick={() =>
                    update(row.key, { clean: row.clean === true ? undefined : true })
                  }
                />
                <Chip
                  label="Greasy"
                  pressed={row.clean === false}
                  onClick={() =>
                    update(row.key, { clean: row.clean === false ? undefined : false })
                  }
                />
              </div>
            )}
          </li>
        ))}
      </ul>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          add();
        }}
      >
        <label htmlFor="add-item">Add a missed item</label>
        <input
          id="add-item"
          placeholder="e.g. pizza box"
          value={added}
          maxLength={120}
          onChange={(e) => setAdded(e.target.value)}
        />
        <button type="submit">Add</button>
      </form>
      <button
        type="button"
        className="button primary"
        disabled={busy || items.length === 0}
        onClick={() => onSort(items)}
      >
        {items.length === 1 ? 'Sort 1 item' : `Sort ${items.length} items`}
      </button>
      {busy && <p role="status">Sorting…</p>}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
