/** Shapes returned by the /v1 API (see backend/wicked_sorted/models.py). */

export type Verdict = 'donate' | 'recycle' | 'special_dropoff' | 'trash' | 'not_sure';

export interface Place {
  name: string;
  note: string;
  website: string;
  address: string;
  hours: string;
  directions_url: string;
  /** Live from Google, e.g. "Open now · closes 3 p.m."; empty if unknown. */
  open_status: string;
  phone: string;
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
  /** More specific names to tap when the item was too vague. */
  suggestions: string[];
}

export interface SortResponse {
  town_covered: boolean;
  cards: Card[];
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
