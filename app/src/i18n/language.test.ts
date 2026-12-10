import { afterEach, expect, test } from 'vitest';

import { currentLanguage, phoneLanguage, saveLanguageChoice } from './language';

afterEach(() => localStorage.clear());

test('follows the phone when we have its language', () => {
  expect(phoneLanguage(['pt-BR', 'en-US'])).toBe('pt');
  expect(phoneLanguage(['es-419'])).toBe('es');
  expect(phoneLanguage(['fr-FR', 'es-US'])).toBe('es');
  expect(phoneLanguage(['fr-FR'])).toBe('en');
});

test('a pick in Settings wins over the phone', () => {
  saveLanguageChoice('pt');
  expect(currentLanguage()).toBe('pt');
  saveLanguageChoice(null);
  expect(currentLanguage()).toBe(phoneLanguage());
});
