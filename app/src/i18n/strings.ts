/**
 * Every label in the app, in English, Spanish and Portuguese.
 *
 * Card text (reasons, next steps, safety tips) comes from the server already
 * translated; these files are only the app's own words. Place names, town
 * names and program names stay in English everywhere.
 */
import { en, type Strings } from './en';
import { es } from './es';
import type { Language } from './language';
import { pt } from './pt';

export type { Strings };

export const STRINGS: Record<Language, Strings> = { en, es, pt };
