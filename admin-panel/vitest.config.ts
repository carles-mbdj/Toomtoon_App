import { defineConfig } from 'vitest/config';

// Separate from vite.config.ts (the build config) to keep the production
// build untouched by test-only setup.
export default defineConfig({
  test: {
    environment: 'jsdom',
    globals: false,
  },
});
