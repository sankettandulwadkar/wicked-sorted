/** Shapes returned by the /v1 API (see backend/wicked_sorted/models.py). */

export type Verdict = 'donate' | 'recycle' | 'special_dropoff' | 'trash' | 'not_sure';

export interface Place {
  name: string;
  note: string;
  website: string;
  address: string;
  hours: string;
  directions_url: string;
  /** Next step when there's no one address, like "Find a bin" or "Book a pickup". */
  action_label?: string;
  action_url?: string;
  /** Live from Google, e.g. "Open now · closes 3 p.m."; empty if unknown. */
  open_status: string;
  /** Two or more people said it is closed or wrong. */
  reported_closed?: boolean;
  phone: string;
  /** Map position, for sorting by distance on the phone; missing for bins and pickups. */
  lat?: number | null;
  lng?: number | null;
}

export interface Card {
  item: string;
  verdict: Verdict;
  reason: string;
  next_step: string;
  rule_ids: string[];
  safety_tip: string;
  question: string;
  /** Show the quiet "Want to sell it instead?" link. */
  sell: boolean;
  /** As the person or the photo said; used for the listing. */
  condition?: 'works' | 'worn' | 'broken' | null;
  places: Place[];
  last_updated: string;
  link: string;
  /** Other names the user may have meant, to tap. */
  suggestions: string[];
  /** The known item a typed word was read as; empty when the name matched. */
  matched_as: string;
  match_confidence: number;
  /** True when the match came from people's confirmations. */
  match_learned: boolean;
  /** Item names in the app's language, keyed by the English name the API knows. */
  names?: Record<string, string>;
}

/** An item name in the card's language, for display; the English name otherwise. */
export function shownName(card: Pick<Card, 'names'>, name: string): string {
  return card.names?.[name] || name;
}

export interface SortResponse {
  town_covered: boolean;
  cards: Card[];
  /** The town's name, as in "Boston's rules"; empty for towns we don't cover. */
  rules_town?: string;
  /** The town's rules page; empty for towns we don't cover. */
  rules_link?: string;
  /** When the town's rules were last checked, as YYYY-MM-DD. */
  rules_checked?: string;
}

/** An item from a photo, shown on the Confirm items screen. */
export interface FoundItem {
  name: string;
  condition: 'works' | 'worn' | 'broken' | null;
  food_packaging: boolean;
  /** The name in the app's language, for display; empty in English. */
  label?: string;
}

export interface IdentifyResponse {
  items: FoundItem[];
}
