import { useState } from 'react'
import { save } from './storage.ts'

/** Light or dark mode. index.html has already picked one before React starts. */
export function useTheme() {
  const page = document.documentElement // The <html> element
  const [dark, setDark] = useState(page.dataset.theme === 'dark')

  function changeTheme(toDark: boolean) {
    const theme = toDark ? 'dark' : 'light'
    page.dataset.theme = theme // Changes the colours, see index.css
    save('theme', theme)
    setDark(toDark)
  }

  return { dark, changeTheme }
}
