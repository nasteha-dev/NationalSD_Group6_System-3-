import { createContext, useContext, useState } from 'react'
import { DICT, STATUS_LABELS } from '../i18n'

const LangCtx = createContext(null)

export function LangProvider({ children }) {
  const [lang, setLangState] = useState(() => localStorage.getItem('nsd_lang') || 'en')
  const setLang = (l) => { localStorage.setItem('nsd_lang', l); setLangState(l) }
  const t = (key) => DICT[lang]?.[key] ?? DICT.en[key] ?? key
  const statusLabel = (s) => STATUS_LABELS[lang]?.[s] ?? s
  return <LangCtx.Provider value={{ lang, setLang, t, statusLabel }}>{children}</LangCtx.Provider>
}
export const useLang = () => useContext(LangCtx)
