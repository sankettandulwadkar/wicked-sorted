/**
 * The person's pickup weekday, saved on the phone only. Boston homes can have
 * two, saved as "mon,fri". Their address is never saved.
 */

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

const DAY_NAMES: Record<string, string> = {
  mon: 'Monday',
  tue: 'Tuesday',
  wed: 'Wednesday',
  thu: 'Thursday',
  fri: 'Friday',
  sat: 'Saturday',
};

/** Turns "mon,fri" into "Monday and Friday". */
export function dayNames(days: string): string {
  return days
    .split(',')
    .filter(Boolean)
    .map((day) => DAY_NAMES[day] ?? day)
    .join(' and ');
}
