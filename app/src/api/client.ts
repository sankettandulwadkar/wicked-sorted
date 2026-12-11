import { currentLanguage } from '../i18n/language';
import { text } from '../i18n/text';
import type { IdentifyResponse, SortResponse } from './types';

export class ApiError extends Error {
  /** True when the request never reached us: no signal. */
  offline = false;
}

async function readResponse<T>(response: Response): Promise<T> {
  if (response.ok) {
    return (await response.json()) as T;
  }
  let message = text().somethingWrong;
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === 'string') {
      message = body.detail;
    }
  } catch {
    // Keep the fallback message.
  }
  throw new ApiError(message);
}

const INSTALL_ID_KEY = 'wicked-sorted.install-id';

/**
 * A random ID made on first launch and kept on the phone. The server only keeps
 * a hash of it, for daily limits and one vote per word. It names no one.
 */
export function installId(): string {
  let id = localStorage.getItem(INSTALL_ID_KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(INSTALL_ID_KEY, id);
  }
  return id;
}

function withId(init: RequestInit): RequestInit {
  const headers = new Headers(init.headers);
  headers.set('X-Install-Id', installId());
  return { ...init, headers };
}

async function send<T = SortResponse>(path: string, init: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, withId(init));
  } catch {
    const error = new ApiError(text().offline);
    error.offline = true;
    throw error;
  }
  return readResponse<T>(response);
}

export type Condition = 'works' | 'worn' | 'broken';

export interface ItemIn {
  name: string;
  condition?: Condition;
  /** False when the user marks food packaging Greasy. */
  clean?: boolean;
}

/** Sorts named items (typed, or answered "Does the item still work?") for a town. */
export function sortItems(
  town: string,
  items: ItemIn[],
  typed = false,
): Promise<SortResponse> {
  return send('/v1/sort', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ town, items, typed, lang: currentLanguage() }),
  });
}

/** Sorts typed item names for a town. */
export function sortTyped(town: string, names: string[]): Promise<SortResponse> {
  return sortItems(
    town,
    names.map((name) => ({ name })),
    true,
  );
}

/** Sorts the items in a photo for a town. */
export function sortPhoto(town: string, photo: Blob): Promise<SortResponse> {
  const form = new FormData();
  form.append('photo', photo, 'scan.jpg');
  form.append('town', town);
  form.append('lang', currentLanguage());
  return send('/v1/sort/photo', { method: 'POST', body: form });
}

/** Names the items in a photo so the user can confirm them before sorting. */
export function identifyPhoto(photo: Blob): Promise<IdentifyResponse> {
  const form = new FormData();
  form.append('photo', photo, 'scan.jpg');
  form.append('lang', currentLanguage());
  return send<IdentifyResponse>('/v1/identify', { method: 'POST', body: form });
}

/** Tells us an item was read right but has no rule yet. Never throws. */
export async function reportMissing(text: string): Promise<void> {
  try {
    await fetch(
      '/v1/match/missing',
      withId({
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      }),
    );
  } catch {
    // Best effort; the card already says we're not sure.
  }
}

/** Teaches the matcher whether a typed word was read right. Never throws. */
export async function sendMatchFeedback(
  text: string,
  name: string,
  correct: boolean,
): Promise<void> {
  try {
    await fetch(
      '/v1/match/feedback',
      withId({
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, name, correct }),
      }),
    );
  } catch {
    // Feedback is best effort; the card already shows the answer.
  }
}

export interface PickupInfo {
  /** False for towns with no curbside pickup, like Weston. */
  curbside: boolean;
  /** True when we can make the calendar; otherwise use the town's own. */
  calendar: boolean;
  official_calendar: string;
  official_name: string;
  note: string;
  upcoming: { date: string; moved_for: string }[];
}

/** The town's pickup options and next pickups. Null when it can't be reached. */
export async function pickupInfo(town: string, day?: string): Promise<PickupInfo | null> {
  const query = new URLSearchParams({ town });
  if (day) query.set('day', day);
  try {
    const response = await fetch(`/v1/pickup?${query}`);
    return response.ok ? ((await response.json()) as PickupInfo) : null;
  } catch {
    return null;
  }
}

/** The .ics file with a year of pickups. Only the town and weekday are sent. */
export function pickupCalendarUrl(town: string, day: string): string {
  return `/v1/pickup.ics?${new URLSearchParams({ town, day })}`;
}

export interface AddressPickups {
  found: boolean;
  /** The home as the town's schedule names it, to confirm the right one. */
  place: string;
  /** Usual pickup weekdays, like ["thu"] or ["mon", "fri"]. */
  days: string[];
  upcoming: { date: string; what: string }[];
  /** A webcal:// feed of the town's own schedule for this home. */
  live_calendar: string;
}

/**
 * Looks up a home's pickup days. The address goes in the request body, is sent
 * once to the town's schedule service, and is never saved anywhere.
 */
export async function lookupPickupDays(
  town: string,
  address: string,
): Promise<AddressPickups> {
  return send<AddressPickups>('/v1/pickup/lookup', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ town, address }),
  });
}

/**
 * Addresses in the town's pickup schedule that start like the typed text.
 * Sent in the body and never saved. Empty on any error: suggestions are a help.
 */
export async function suggestAddresses(town: string, text: string): Promise<string[]> {
  try {
    const body = await send<{ addresses: string[] }>('/v1/pickup/suggest', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ town, text }),
    });
    return body.addresses;
  } catch {
    return [];
  }
}

/** Adds one to an anonymous pilot total, like "thumbs_up#recycle". Never throws. */
export async function countEvent(name: string): Promise<void> {
  try {
    await fetch(
      '/v1/event',
      withId({
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name }),
      }),
    );
  } catch {
    // Totals are best effort.
  }
}

export type ReportReason = 'wrong_bin' | 'place_wrong' | 'other';

export interface ProblemReport {
  town: string;
  item: string;
  verdict: string;
  rule_ids: string[];
  place?: string;
  address?: string;
  reason: ReportReason;
  note?: string;
}

/** Sends a wrong-answer or wrong-place report; true once it's saved. */
export async function sendReport(report: ProblemReport): Promise<boolean> {
  try {
    const response = await fetch(
      '/v1/report',
      withId({
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(report),
      }),
    );
    return response.ok;
  } catch {
    return false;
  }
}

export interface Listing {
  title: string;
  description: string;
}

/** Asks Claude for a listing to copy. No price: the person sets their own. */
export function writeListing(
  item: string,
  condition: 'works' | 'worn',
  lang: string,
): Promise<Listing> {
  return send<Listing>('/v1/listing', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ item, condition, lang }),
  });
}
