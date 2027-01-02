import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import App from './App.tsx'
import LanguageProvider from './language/LanguageProvider.tsx'

function openSite() {
  render(
    <LanguageProvider>
      <App />
    </LanguageProvider>,
  )
}

test('starts in Swedish', () => {
  openSite()

  expect(screen.getByRole('heading')).toHaveTextContent('Boka tid')
  expect(document.documentElement).toHaveAttribute('lang', 'sv')
})

test('switches to English and remembers it', async () => {
  openSite()
  await userEvent.click(screen.getByRole('switch', { name: 'English' }))

  expect(screen.getByRole('heading')).toHaveTextContent('Book a time')
  expect(document.documentElement).toHaveAttribute('lang', 'en')

  cleanup() // The visitor leaves and comes back
  openSite()
  expect(screen.getByRole('heading')).toHaveTextContent('Book a time')
})

test('switches to dark mode and back', async () => {
  openSite()
  const darkMode = screen.getByRole('switch', { name: 'Mörkt läge' })

  await userEvent.click(darkMode)
  expect(darkMode).toBeChecked()
  expect(document.documentElement).toHaveAttribute('data-theme', 'dark')
  expect(localStorage.getItem('theme')).toBe('dark')

  await userEvent.click(darkMode)
  expect(darkMode).not.toBeChecked()
  expect(document.documentElement).toHaveAttribute('data-theme', 'light')
  expect(localStorage.getItem('theme')).toBe('light')
})

test('fades the corner switches when someone scrolls down', () => {
  openSite()
  const corner = screen.getByRole('group', { name: 'Språk och färger' })
  expect(corner).not.toHaveClass('corner-faded')

  window.scrollY = 300
  fireEvent.scroll(window)
  expect(corner).toHaveClass('corner-faded')

  window.scrollY = 0
  fireEvent.scroll(window)
  expect(corner).not.toHaveClass('corner-faded')
})

test('works when the browser blocks storage', async () => {
  const blocked = () => {
    throw new Error('blocked')
  }
  vi.spyOn(Storage.prototype, 'getItem').mockImplementation(blocked)
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(blocked)

  openSite()
  await userEvent.click(screen.getByRole('switch', { name: 'English' }))

  expect(screen.getByRole('heading')).toHaveTextContent('Book a time')
})
