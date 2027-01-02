import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom', // A pretend browser, so the tests can click on things
    setupFiles: './src/test-setup.ts',
  },
})
