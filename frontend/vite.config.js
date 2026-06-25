import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Vite config for the Ticket Analyzer frontend.
//
// `base: '/'` keeps the bundle paths absolute so the production build
// works under any host. The API is reached through the Nginx
// reverse-proxy at /api — see frontend/nginx.conf.

export default defineConfig({
  plugins: [react()],
  base: '/',
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api/, ''),
      },
    },
  },
})
