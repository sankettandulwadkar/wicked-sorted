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
  sell: boolean;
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
}

export interface IdentifyResponse {
  items: FoundItem[];
}
