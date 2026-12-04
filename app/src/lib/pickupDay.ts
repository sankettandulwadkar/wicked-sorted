/** The person's pickup weekday, saved on the phone only. */

export const WEEKDAYS: [string, string][] = [
  ['mon', 'Mon'],
  ['tue', 'Tue'],
  ['wed', 'Wed'],
  ['thu', 'Thu'],
  ['fri', 'Fri'],
];

const KEY = 'wicked-sorted.pickup-day';

export function loadPickupDay(): string {
  return localStorage.getItem(KEY) ?? '';
}

export function savePickupDay(day: string): void {
  localStorage.setItem(KEY, day);
}

/** Turns "2026-12-10" into "Thu, Dec 10". */
export function pickupLabel(iso: string): string {
  const [year, month, day] = iso.split('-').map(Number);
  return new Date(year, month - 1, day).toLocaleDateString('en-US', {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
  });
}
