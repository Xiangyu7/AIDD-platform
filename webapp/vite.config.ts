import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  base: './',
  server: {
    port: 8080,
    host: '0.0.0.0',
    proxy: {
      '/api': {
        target: 'http://localhost:8004',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, '')
      },
      '/pipeline': {
        target: 'http://localhost:8004',
        changeOrigin: true
      },
      '/preprocess': {
        target: 'http://localhost:8001',
        changeOrigin: true
      },
      '/inference': {
        target: 'http://localhost:8002',
        changeOrigin: true
      },
      '/generation': {
        target: 'http://localhost:8003',
        changeOrigin: true
      }
    }
  }
})
