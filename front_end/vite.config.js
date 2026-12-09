import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig(({ command }) => ({
  plugins: [react()],
  publicDir: command === 'build' ? 'public-demo' : 'public',
  server: {
    proxy: {
      // Used when VITE_WATCH_API_URL is unset in development.
      '/identify': 'http://127.0.0.1:8000',
    },
  },
}))
