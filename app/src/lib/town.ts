/** The user's town, saved on the phone only. */

export const PILOT_TOWNS = ['Boston', 'Cambridge', 'Milton', 'Somerville', 'Weston'];

const KEY = 'wicked-sorted.town';

export function loadTown(): string | null {
  return localStorage.getItem(KEY);
}

export function saveTown(town: string): void {
  localStorage.setItem(KEY, town);
}
