/** The current language's labels, for components (useText) and plain code (text). */
import { createContext, useContext, useEffect, type ReactNode } from 'react';

import { currentLanguage, type Language } from './language';
import { STRINGS, type Strings } from './strings';

interface LanguageState {
  language: Language;
  /** The person's pick from Settings, or null to follow the phone. */
  choose: (language: Language | null) => void;
}

const LanguageContext = createContext<LanguageState>({
  language: 'en',
  choose: () => undefined,
});

export function LanguageProvider({
  language,
  choose,
  children,
}: LanguageState & { children: ReactNode }) {
  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);
  return (
    <LanguageContext.Provider value={{ language, choose }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage(): LanguageState {
  return useContext(LanguageContext);
}

export function useText(): Strings {
  return STRINGS[useLanguage().language];
}

/** The labels for the saved or phone language, outside components. */
export function text(): Strings {
  return STRINGS[currentLanguage()];
}
