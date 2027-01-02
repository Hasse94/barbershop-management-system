import { createContext, useContext } from 'react'
import en from './en.ts'
import sv from './sv.ts'

export const texts = { sv, en }
export type Language = keyof typeof texts // 'sv' or 'en'

type LanguageValue = {
  language: Language
  changeLanguage: (newLanguage: Language) => void
  t: typeof sv
}

export const LanguageContext = createContext<LanguageValue | null>(null)

/** The chosen language, a way to change it, and t: all texts in that language. */
export function useLanguage() {
  const value = useContext(LanguageContext)
  if (!value) throw new Error('useLanguage only works inside LanguageProvider')
  return value
}
