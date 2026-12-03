import type { Verdict } from '../api/types';

/** Every verdict shows a word, never color alone. */
export const VERDICT_LABELS: Record<Verdict, string> = {
  donate: 'Donate',
  recycle: 'Recycle',
  special_dropoff: 'Drop-off',
  trash: 'Trash',
  not_sure: 'Not sure',
};
