import { useEffect, useState, type ReactNode } from 'react'
import { load, save } from '../storage.ts'
import { LanguageContext, texts, type Language } from './useLanguage.ts'

function savedLanguage(): Language {
  return load('language') === 'en' ? 'en' : 'sv' // Swedish on the first visit
}

/** Shares the chosen language with every component inside it. */
export default function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState(savedLanguage)

  // Screen readers and translation tools look at <html lang="...">
  useEffect(() => {
    document.documentElement.lang = language
  }, [language])

  function changeLanguage(newLanguage: Language) {
    setLanguage(newLanguage)
    save('language', newLanguage)
  }

  return (
    <LanguageContext value={{ language, changeLanguage, t: texts[language] }}>
      {children}
    </LanguageContext>
  )
}
