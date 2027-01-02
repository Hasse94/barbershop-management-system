import { useTheme } from '../useTheme.ts'
import { MoonIcon, SunIcon } from './icons.tsx'
import Switch from './Switch.tsx'
import './Header.css'

/** The top of every page. */
export default function Header() {
  const { dark, changeTheme } = useTheme()

  return (
    <header className="header">
      <span className="brand">Barbershop Management System</span>
      <Switch
        label="Mörkt läge"
        left={<SunIcon />}
        right={<MoonIcon />}
        on={dark}
        onChange={changeTheme}
      />
    </header>
  )
}
