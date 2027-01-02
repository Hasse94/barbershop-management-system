import { useLanguage } from '../language/useLanguage.ts'
import { useScrolled } from '../useScrolled.ts'
import { useTheme } from '../useTheme.ts'
import { MoonIcon, SunIcon } from './icons.tsx'
import Switch from './Switch.tsx'
import './CornerSwitches.css'

/** Language and dark mode, in the bottom right corner of every page. */
export default function CornerSwitches() {
  const { language, changeLanguage, t } = useLanguage()
  const { dark, changeTheme } = useTheme()
  const scrolled = useScrolled()

  return (
    <div role="group" aria-label={t.settings} className={scrolled ? 'corner corner-faded' : 'corner'}>
      <Switch
        label="English"
        left="SV"
        right="EN"
        on={language === 'en'}
        onChange={(on) => changeLanguage(on ? 'en' : 'sv')}
      />
      <Switch
        label={t.darkMode}
        left={<SunIcon />}
        right={<MoonIcon />}
        on={dark}
        onChange={changeTheme}
      />
    </div>
  )
}
