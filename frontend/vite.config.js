import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Dev: proxy /api ke FastAPI (:8000) supaya tanpa CORS.
// Prod: `npm run build` -> dist/, di-serve oleh FastAPI (server.py).
export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: { '/api': 'http://localhost:8000' },
  },
})
