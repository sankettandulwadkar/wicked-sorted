/** The app's language: follows the phone unless the person picks one in Settings. */

export const LANGUAGES = {
  en: 'English',
  es: 'Español',
  pt: 'Português',
} as const;

export type Language = keyof typeof LANGUAGES;

const KEY = 'wicked-sorted.language';

function isLanguage(value: string | null | undefined): value is Language {
  return value != null && value in LANGUAGES;
}

/** The language the phone prefers, if we have it; English otherwise. */
export function phoneLanguage(
  preferred: readonly string[] = navigator.languages ?? [],
): Language {
  for (const tag of preferred) {
    const base = tag.toLowerCase().split('-')[0];
    if (isLanguage(base)) return base;
  }
  return 'en';
}

/** The person's own pick from Settings, or null to follow the phone. */
export function loadLanguageChoice(): Language | null {
  const saved = localStorage.getItem(KEY);
  return isLanguage(saved) ? saved : null;
}

export function saveLanguageChoice(language: Language | null): void {
  if (language) localStorage.setItem(KEY, language);
  else localStorage.removeItem(KEY);
}

export function currentLanguage(): Language {
  return loadLanguageChoice() ?? phoneLanguage();
}
