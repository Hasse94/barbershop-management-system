import { useLanguage } from '../language/useLanguage.ts'
import { useTheme } from '../useTheme.ts'
import { MoonIcon, SunIcon } from './icons.tsx'
import Switch from './Switch.tsx'
import './Header.css'

/** The top of every page. */
export default function Header() {
  const { language, changeLanguage, t } = useLanguage()
  const { dark, changeTheme } = useTheme()

  return (
    <header className="header">
      <span className="brand">Barbershop Management System</span>
      <div className="menu">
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
    </header>
  )
}
