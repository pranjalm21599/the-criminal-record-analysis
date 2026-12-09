import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/graph': {
        target: 'http://localhost:8002',
        changeOrigin: true,
      },
      '/analysis': {
        target: 'http://localhost:8003',
        changeOrigin: true,
      },
      '/chat': {
        target: 'http://localhost:8004',
        changeOrigin: true,
      }
    }
  }
})