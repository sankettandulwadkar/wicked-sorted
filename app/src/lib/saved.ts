import { text } from '../i18n/text';
import type { SortResponse } from '../api/types';

/** The last results, kept on the phone so they still show with no signal. */
export interface SavedResult {
  town: string;
  result: SortResponse;
  /** When the results were saved, as an ISO time. */
  savedAt: string;
}

const KEY = 'wicked-sorted.last-result';

export function saveLast(town: string, result: SortResponse): void {
  const saved: SavedResult = { town, result, savedAt: new Date().toISOString() };
  try {
    localStorage.setItem(KEY, JSON.stringify(saved));
  } catch {
    // Storage full or blocked: offline results are a nice-to-have.
  }
}

export function loadLast(): SavedResult | null {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as SavedResult) : null;
  } catch {
    return null;
  }
}

/** Deletes the results saved on this phone. The town and settings stay. */
export function clearSaved(): void {
  localStorage.removeItem(KEY);
}

/** "Dec 4, 7:40 PM". */
export function savedLabel(saved: SavedResult): string {
  return new Date(saved.savedAt).toLocaleString(text().locale, {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}
