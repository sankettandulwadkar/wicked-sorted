/// <reference types="vitest" />
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// The dev server listens on the local network so a phone on the same Wi-Fi
// can open it, and forwards /v1 calls to the API running on this machine.
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    proxy: { '/v1': 'http://127.0.0.1:8000' },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test-setup.ts'],
    coverage: {
      provider: 'v8',
      include: ['src/**/*.{ts,tsx}'],
      exclude: ['src/main.tsx', 'src/test-setup.ts', 'src/**/*.test.{ts,tsx}'],
      reporter: ['text', 'lcov', 'cobertura'],
      thresholds: { lines: 85, functions: 85, branches: 85, statements: 85 },
    },
  },
});
