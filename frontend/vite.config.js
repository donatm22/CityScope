import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // The browser calls /api on this server, so the backend needs no CORS setup.
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
