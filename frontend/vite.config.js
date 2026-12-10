import fs from 'fs'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const inDocker = fs.existsSync('/.dockerenv')
const apiTarget = inDocker ? 'http://api:8000' : 'http://localhost:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: apiTarget,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
      '/graph': {
        target: apiTarget,
        changeOrigin: true,
      },
      '/analysis': {
        target: apiTarget,
        changeOrigin: true,
      },
      '/chat': {
        target: apiTarget,
        changeOrigin: true,
      }
    }
  }
})