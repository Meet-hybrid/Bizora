import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The browser talks to same-origin /api/* paths; Vite proxies them to the
// FastAPI backend on :8000. This keeps the SPA free of CORS issues in dev
// (the backend stays a separate service, exactly as the API-only backend was
// designed). Requests are rewritten: /api/auth/login -> /auth/login.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
