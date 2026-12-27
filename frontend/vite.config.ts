import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  base: './',
  server: { port: 26511, strictPort: true },
  // Top-level await in main.ts; the page only runs in the app's own browser.
  build: { target: 'chrome140' },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.ts'],
    css: { include: /shell\.css/ },
  },
})
