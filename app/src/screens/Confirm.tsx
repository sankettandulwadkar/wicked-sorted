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

function toRows(found: FoundItem[]): Row[] {
  return found.map((item, key) => ({
    key,
    name: item.name,
    condition: item.condition ?? undefined,
    foodPackaging: item.food_packaging,
  }));
}

function TrashIcon() {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M9 3h6l1 2h4v2H4V5h4l1-2zm-3 6h12l-1 12H7L6 9zm4 2v8h2v-8h-2zm4 0v8h2v-8h-2z"
      />
    </svg>
  );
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
    <section className="confirm">
      <div className="town-bar">
        <button type="button" className="tile" onClick={onBack}>
          ← Retake photo
        </button>
      </div>
      <h1>Is this everything?</h1>
      <p className="hint">Tap a name to fix it, or remove what isn&apos;t there.</p>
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
                className="icon-button"
                aria-label={`Remove ${row.name}`}
                onClick={() => setRows(rows.filter((r) => r.key !== row.key))}
              >
                <TrashIcon />
              </button>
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
        className="add-row"
        onSubmit={(event) => {
          event.preventDefault();
          add();
        }}
      >
        <label htmlFor="add-item">Add a missed item</label>
        <div className="confirm-row">
          <input
            id="add-item"
            placeholder="e.g. pizza box"
            value={added}
            maxLength={120}
            onChange={(e) => setAdded(e.target.value)}
          />
          <button type="submit">Add</button>
        </div>
      </form>
      <div className="sort-bar">
        {busy && <p role="status">Sorting…</p>}
        {error && <p role="alert">{error}</p>}
        <button
          type="button"
          className="button primary"
          disabled={busy || items.length === 0}
          onClick={() => onSort(items)}
        >
          {items.length === 1 ? 'Sort 1 item' : `Sort ${items.length} items`}
        </button>
      </div>
    </section>
  );
}
