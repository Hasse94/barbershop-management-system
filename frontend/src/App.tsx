import CornerSwitches from './components/CornerSwitches.tsx'
import Header from './components/Header.tsx'
import { useLanguage } from './language/useLanguage.ts'

/** Everything you see on the site. */
export default function App() {
  const { t } = useLanguage()

  return (
    <>
      <Header />
      <main>
        <h1>{t.bookTime}</h1>
      </main>
      <CornerSwitches />
    </>
  )
}
