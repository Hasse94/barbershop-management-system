import sv from './sv.ts'

// "typeof sv" means: the same texts as in sv.ts. Forget one and the build stops.
const en: typeof sv = {
  bookTime: 'Book a time',
  settings: 'Language and colours',
  darkMode: 'Dark mode',
}

export default en
