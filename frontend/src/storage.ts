// Small choices that the browser remembers between visits, such as the language.
// A browser can block storage. Then the site still works, but forgets the choice.

export function load(key: string) {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

export function save(key: string, value: string) {
  try {
    localStorage.setItem(key, value)
  } catch {
    // Nothing to do: the choice is used until the page is closed
  }
}
